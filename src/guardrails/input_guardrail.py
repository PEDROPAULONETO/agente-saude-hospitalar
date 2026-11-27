import json
import re
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class InputGuardrailResult(BaseModel):
    allowed: bool = Field(..., description="True se a entrada for segura e simulada")
    reasons: List[str] = Field(default_factory=list, description="Motivos de bloqueio")
    sanitized_hint: str = Field(
        default="",
        description="Orientacao para reenviar usando dados ficticios",
    )


CPF_PATTERN = re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b")
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_PATTERN = re.compile(
    r"(?:\+55\s?)?\(?\d{2}\)?\s*(?:9\s?)?\d{4}[-.\s]?\d{4}\b"
)
DOC_ID_PATTERN = re.compile(
    r"\b(?:cpf|rg|cns|prontu[aá]rio|matricula|cart[aã]o\s*sus)\s*[:#-]?\s*\d[\d.\-/]{3,}\b",
    re.IGNORECASE,
)
EXPLICIT_NAME_PATTERN = re.compile(
    r"\b(?:meu\s+nome\s+[eé]|me\s+chamo|paciente\s+[A-Z][a-zà-ú]+(?:\s+[A-Z][a-zà-ú]+)+)\b",
)


def _extract_text(response: Any) -> str:
    content = response.content if hasattr(response, "content") else response
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: List[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                if isinstance(item.get("text"), str):
                    parts.append(item["text"])
                elif isinstance(item.get("content"), str):
                    parts.append(item["content"])
            elif hasattr(item, "text") and isinstance(item.text, str):
                parts.append(item.text)
        return "\n".join(parts).strip()
    return str(content) if content is not None else ""


def _check_cpf_digits(raw_cpf: str) -> bool:
    """Valida se a sequencia de 11 digitos e um CPF matematicamente valido."""
    digits = re.sub(r"\D", "", raw_cpf)
    if len(digits) != 11 or digits == digits[0] * 11:
        return False

    soma1 = sum(int(digits[i]) * (10 - i) for i in range(9))
    dig1 = (soma1 * 10) % 11
    dig1 = 0 if dig1 == 10 else dig1

    soma2 = sum(int(digits[i]) * (11 - i) for i in range(10))
    dig2 = (soma2 * 10) % 11
    dig2 = 0 if dig2 == 10 else dig2

    return digits[9] == str(dig1) and digits[10] == str(dig2)


class InputGuardrail:
    """
    Bloqueia dados pessoais identificaveis (CPF, nomes reais, contatos, documentos)
    e exige o uso de identificadores/casos simulados.
    """

    def __init__(self, llm_classifier: Optional[Any] = None):
        """
        llm_classifier: opcional. Qualquer chat model LangChain (Gemini ou OpenAI)
        para detectar nomes proprios ou dados reais que passarem pelas regex.
        """
        self.llm_classifier = llm_classifier

    def _run_regex_checks(self, text: str) -> List[str]:
        reasons: List[str] = []

        for match in CPF_PATTERN.findall(text):
            if _check_cpf_digits(match):
                reasons.append("Possivel numero de CPF detectado.")
                break

        if EMAIL_PATTERN.search(text):
            reasons.append("Endereco de e-mail detectado.")

        if PHONE_PATTERN.search(text):
            reasons.append("Numero de telefone detectado.")

        if DOC_ID_PATTERN.search(text):
            reasons.append("Numero de documento, CNS ou prontuario detectado.")

        if EXPLICIT_NAME_PATTERN.search(text):
            reasons.append("Possivel nome proprio ou identificacao pessoal detectada.")

        return reasons

    def _run_llm_pii_check(self, text: str) -> List[str]:
        if not self.llm_classifier:
            return []

        prompt = (
            "Analise o texto abaixo e identifique se ha NOME PROPRIO REAL de pessoa, "
            "CPF, RG, telefone, endereco real, numero de prontuario ou dado clinico identificavel "
            "de uma pessoa real. Responda APENAS em JSON valido no formato:\n"
            '{"has_real_pii": true/false, "reasons": ["motivo curto"]}\n\n'
            f"Texto: {text}"
        )

        response = self.llm_classifier.invoke(prompt)
        content = _extract_text(response)
        cleaned = re.sub(r"```(?:json)?|```", "", content).strip()

        # Extrai apenas o objeto JSON caso haja algum texto extra ao redor
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        json_str = match.group(0) if match else cleaned

        try:
            data: Dict[str, Any] = json.loads(json_str)
            if data.get("has_real_pii") is True:
                return data.get("reasons") or [
                    "Dado pessoal ou nome real identificado pelo classificador."
                ]
        except json.JSONDecodeError:
            return ["Nao foi possivel confirmar a ausencia de dados reais com seguranca."]

        return []

    def validate(self, text: str) -> InputGuardrailResult:
        if not text or not text.strip():
            return InputGuardrailResult(
                allowed=False,
                reasons=["A entrada esta vazia."],
                sanitized_hint=(
                    "Informe um caso simulado, por exemplo: "
                    "'ID PAC-SIM-001, dor de cabeca ha 2 dias, intensidade 5/10.'"
                ),
            )

        reasons = self._run_regex_checks(text)
        reasons.extend(self._run_llm_pii_check(text))

        unique_reasons = list(dict.fromkeys(reasons))

        if unique_reasons:
            return InputGuardrailResult(
                allowed=False,
                reasons=unique_reasons,
                sanitized_hint=(
                    "Entrada bloqueada por conter ou sugerir dados reais/identificaveis. "
                    "Use apenas dados ficticios (ex.: ID 'PAC-SIM-001', idade ficticia e sintomas simulados)."
                ),
            )

        return InputGuardrailResult(allowed=True, reasons=[], sanitized_hint="")