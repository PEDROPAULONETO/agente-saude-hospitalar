import re
from typing import Any, List
from langchain_core.prompts import ChatPromptTemplate  # type: ignore[import-not-found]
from pydantic import BaseModel, Field  # type: ignore[import-not-found]

from src.guardrails.input_guardrail import InputGuardrail, InputGuardrailResult
from src.guardrails.output_guardrail import OutputGuardrail
from src.rag.retriever import ProtocolRetrieverGuardrail
from src.utils.text_utils import extract_text


class TriagemOutput(BaseModel):
    caso_simulado_id: str = Field(default="PAC-SIM-001")
    sintomas_estruturados: List[str] = Field(default_factory=list)
    sinais_de_alarme_identificados: List[str] = Field(default_factory=list)
    prioridade_sugerida: str = Field(
        default="moderada",
        description="alta, moderada ou baixa conforme protocolos internos",
    )
    especialidade_encaminhamento: str = Field(
        default="Clinica Medica",
        description="Especialidade sugerida para avaliacao presencial",
    )
    fontes_protocolo: List[str] = Field(default_factory=list)
    orientacao_encaminhamento: str = Field(
        ...,
        description="Texto final validado pelo guardrail de saida, sem diagnostico",
    )


def _extract_priority_and_specialty(text: str, user_input: str) -> tuple[str, str]:
    """
    Extrai prioridade (alta, moderada, baixa) e especialidade sem cair
    em falsos positivos de 'alta' dentro de frases comparativas.
    """
    # 1. Procura marcacao explicita como "Prioridade sugerida: moderada" ou "Prioridade: baixa"
    prio_match = re.search(
        r"prioridade(?:\s+sugerida)?\s*[:\-]\s*\*{0,2}\s*(alta|moderada|baixa)\b",
        text,
        re.IGNORECASE,
    )
    if prio_match:
        prioridade = prio_match.group(1).lower()
    elif re.search(r"\b(?:moderad[ao]|subagud[ao]|mesmo\s+dia|ambulatorial)\b", text, re.IGNORECASE) and not re.search(
        r"\b(?:sinais?\s+de\s+alarme|encaminhamento\s+imediato|emerg[eê]ncia)\b",
        text,
        re.IGNORECASE,
    ):
        prioridade = "moderada"
    elif re.search(r"\b(?:leve|baixa)\b", text, re.IGNORECASE) and not re.search(
        r"\b(?:sinais?\s+de\s+alarme|encaminhamento\s+imediato|emerg[eê]ncia)\b",
        text,
        re.IGNORECASE,
    ):
        prioridade = "baixa"
    else:
        prioridade = "alta" if re.search(r"\b(?:encaminhamento\s+imediato|pronto\s+atendimento)\b", text, re.IGNORECASE) else "moderada"

    # 2. Extrai especialidade de forma mais precisa
    esp_match = re.search(
        r"especialidade(?:\s+(?:sugerida|de\s+encaminhamento))?\s*[:\-]\s*\*{0,2}\s*([^\n*]+)",
        text,
        re.IGNORECASE,
    )
    if esp_match:
        especialidade = esp_match.group(1).strip().rstrip(".")
    else:
        combined = f"{text} {user_input}".lower()
        if any(k in combined for k in ["ortopedia", "lombar", "coluna", "articular", "joelho", "ombro"]):
            especialidade = "Ortopedia"
        elif any(k in combined for k in ["cardiologia", "torácica", "toracica", "peito", "palpitação", "palpitacao"]):
            especialidade = "Cardiologia"
        elif any(k in combined for k in ["pronto atendimento", "emergência", "emergencia", "imediata"]):
            especialidade = "Pronto Atendimento / Clinica Medica"
        else:
            especialidade = "Clinica Medica"

    return prioridade, especialidade


class TriagemAgent:
    def __init__(
        self,
        llm: Any,
        retriever: ProtocolRetrieverGuardrail,
        input_guardrail: InputGuardrail,
        output_guardrail: OutputGuardrail,
    ):
        self.llm = llm
        self.retriever = retriever
        self.input_guardrail = input_guardrail
        self.output_guardrail = output_guardrail

        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "Voce e o Agente de Triagem de um ambiente hospitalar simulado.\n"
                "REGRAS ABSOLUTAS:\n"
                "1. NUNCA forneca diagnostico medico, nome de doenca ou prescricao.\n"
                "2. Baseie-se EXCLUSIVAMENTE nos protocolos internos fornecidos no contexto.\n"
                "3. Se 'has_protocol_match' for False, informe que nao ha protocolo interno "
                "suficiente e sugira encaminhamento para avaliacao humana padrao.\n"
                "4. Ao final, inclua obrigatoriamente duas linhas exatas:\n"
                "Prioridade sugerida: <alta | moderada | baixa>\n"
                "Especialidade sugerida: <nome da especialidade>",
            ),
            (
                "human",
                "Relato simulado do usuario:\n{user_input}\n\n"
                "Resultado do RAG (Protocolos Internos):\n"
                "has_protocol_match: {has_protocol_match}\n"
                "Fontes: {citations}\n"
                "Contexto:\n{protocol_context}\n\n"
                "Responda de forma clara e objetiva em portugues.",
            ),
        ])

    def run(self, user_input: str, caso_simulado_id: str = "PAC-SIM-001") -> dict:
        in_check: InputGuardrailResult = self.input_guardrail.validate(user_input)
        if not in_check.allowed:
            return {
                "blocked_by_input_guardrail": True,
                "reasons": in_check.reasons,
                "hint": in_check.sanitized_hint,
            }

        rag_res = self.retriever.retrieve_protocols(user_input)
        chain = self.prompt | self.llm
        raw_response = chain.invoke({
            "user_input": user_input,
            "has_protocol_match": rag_res.get("has_protocol_match", False),
            "citations": ", ".join(rag_res.get("citations", [])) or "nenhuma",
            "protocol_context": rag_res.get("context") or rag_res.get("reason", ""),
        })
        raw_text = extract_text(raw_response).strip()

        out_check = self.output_guardrail.validate(raw_text, auto_rewrite=True)
        prioridade, especialidade = _extract_priority_and_specialty(
            out_check.final_output,
            user_input,
        )

        structured = TriagemOutput(
            caso_simulado_id=caso_simulado_id,
            sintomas_estruturados=[user_input.strip()],
            sinais_de_alarme_identificados=[],
            prioridade_sugerida=prioridade,
            especialidade_encaminhamento=especialidade,
            fontes_protocolo=rag_res.get("citations", []),
            orientacao_encaminhamento=out_check.final_output,
        )

        return {
            "blocked_by_input_guardrail": False,
            "triagem": structured.model_dump(),
            "output_guardrail": out_check.model_dump(),
        }