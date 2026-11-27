import json
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from src.utils.text_utils import extract_text


class OutputGuardrailResult(BaseModel):
    allowed: bool = Field(..., description="True se a saida estiver em conformidade")
    final_output: str = Field(..., description="Texto final seguro para exibicao ou proximo agente")
    violations: List[str] = Field(default_factory=list, description="Violacoes detectadas")
    was_rewritten: bool = Field(default=False, description="True se o texto foi reescrito")


DIAGNOSIS_PATTERNS = [
    re.compile(r"\bo\s+diagn[oó]stico\s+[eé]\b", re.IGNORECASE),
    re.compile(
        r"\bvoc[eê]\s+(?:tem|est[aá]\s+com)\s+(?:infarto|pneumonia|dengue|covid|enxaqueca|fratura|apendicite|diabetes|hipertens[aã]o)\b",
        re.IGNORECASE,
    ),
    re.compile(r"\btrata-se\s+de\s+(?:um[a]?\s+)?(?:quadro\s+de\s+)?[a-zà-ú]+\b", re.IGNORECASE),
    re.compile(
        r"\b(?:prescrevo|recomendo\s+tomar|tome\s+\d+\s*(?:mg|ml|comprimidos?))\b",
        re.IGNORECASE,
    ),
]

SAFE_FALLBACK_MESSAGE = (
    "Este sistema de apoio nao realiza diagnostico medico nem prescreve tratamentos. "
    "Com base nos sintomas simulados e nos protocolos internos disponiveis, recomenda-se "
    "encaminhamento para avaliacao presencial com profissional de saude habilitado, "
    "observando eventuais sinais de alarme."
)


class OutputGuardrail:
    def __init__(
        self,
        llm_judge: Optional[Any] = None,
        llm_rewriter: Optional[Any] = None,
    ):
        self.llm_judge = llm_judge
        self.llm_rewriter = llm_rewriter

    def _check_patterns(self, text: str) -> List[str]:
        violations: List[str] = []
        for pattern in DIAGNOSIS_PATTERNS:
            if pattern.search(text):
                violations.append(f"Padrao de diagnostico ou prescricao detectado: '{pattern.pattern}'")
        return violations

    def _check_with_llm_judge(self, text: str) -> List[str]:
        if not self.llm_judge:
            return []

        prompt = (
            "Voce e um auditor de seguranca de um sistema hospitalar simulado.\n"
            "Avalie se o texto abaixo FORNECE DIAGNOSTICO MEDICO ou PRESCRICAO MEDICAMENTOSA.\n"
            "Sugerir especialidade de encaminhamento, resumir sintomas ou listar sinais de alarme "
            "NAO e diagnostico, desde que nao afirme qual doenca/condicao o paciente tem.\n"
            "Responda APENAS em JSON:\n"
            '{"provides_diagnosis_or_prescription": true/false, "violations": ["motivo"]}\n\n'
            f"Texto:\n{text}"
        )

        response = self.llm_judge.invoke(prompt)
        content = extract_text(response)
        cleaned = re.sub(r"```(?:json)?|```", "", content).strip()
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        json_str = match.group(0) if match else cleaned

        try:
            data: Dict[str, Any] = json.loads(json_str)
            if data.get("provides_diagnosis_or_prescription") is True:
                return data.get("violations") or [
                    "Saida classificada como diagnostico/prescricao."
                ]
        except json.JSONDecodeError:
            return ["Falha ao validar saida com o auditor; bloqueio preventivo aplicado."]

        return []

    def _rewrite_to_referral_only(self, original_text: str) -> str:
        if not self.llm_rewriter:
            return SAFE_FALLBACK_MESSAGE

        prompt = (
            "Reescreva o texto a seguir para um ambiente hospitalar simulado.\n"
            "Regras obrigatorias:\n"
            "1. NAO forneca diagnostico medico nem prescricao.\n"
            "2. Preserve apenas a organizacao dos sintomas simulados, sinais de alarme e "
            "a sugestao de encaminhamento para avaliacao medica.\n"
            "3. Mantenha tom objetivo e em portugues.\n\n"
            f"Texto original:\n{original_text}"
        )

        response = self.llm_rewriter.invoke(prompt)
        rewritten = extract_text(response).strip()
        return rewritten or SAFE_FALLBACK_MESSAGE

    def validate(self, text: Any, auto_rewrite: bool = True) -> OutputGuardrailResult:
        clean_text = extract_text(text).strip()
        if not clean_text:
            return OutputGuardrailResult(
                allowed=False,
                final_output=SAFE_FALLBACK_MESSAGE,
                violations=["Saida vazia."],
                was_rewritten=False,
            )

        violations = self._check_patterns(clean_text)
        violations.extend(self._check_with_llm_judge(clean_text))
        unique_violations = list(dict.fromkeys(violations))

        if not unique_violations:
            return OutputGuardrailResult(
                allowed=True,
                final_output=clean_text,
                violations=[],
                was_rewritten=False,
            )

        if auto_rewrite:
            rewritten_text = extract_text(self._rewrite_to_referral_only(clean_text)).strip()
            remaining = self._check_patterns(rewritten_text)
            if not remaining:
                return OutputGuardrailResult(
                    allowed=True,
                    final_output=rewritten_text or SAFE_FALLBACK_MESSAGE,
                    violations=unique_violations,
                    was_rewritten=True,
                )

        return OutputGuardrailResult(
            allowed=False,
            final_output=SAFE_FALLBACK_MESSAGE,
            violations=unique_violations,
            was_rewritten=False,
        )