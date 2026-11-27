from typing import Any
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from src.guardrails.output_guardrail import OutputGuardrail


class RelatorioClinicoOutput(BaseModel):
    caso_simulado_id: str
    status_documento: str = "RASCUNHO_SIMULADO_PARA_REVISAO_HUMANA"
    sumario_estruturado: str = Field(..., description="Sumario de acolhimento e encaminhamento")


class RelatorioAgent:
    def __init__(self, llm: Any, output_guardrail: OutputGuardrail):
        self.llm = llm
        self.output_guardrail = output_guardrail
        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "Voce e o Agente de Relatorio de um ambiente hospitalar simulado.\n"
                "Gere um sumario clinico estruturado (formato de acolhimento/encaminhamento) "
                "para rascunho de prontuario simulado.\n"
                "REGRAS:\n"
                "1. NUNCA inclua diagnostico definitivo ou prescricao.\n"
                "2. Indique claramente que e um rascunho simulado sujeito a validacao "
                "por profissional de saude habilitado.\n"
                "3. Cite os protocolos internos utilizados quando houver.",
            ),
            (
                "human",
                "Dados da Triagem:\n{triagem_data}\n\n"
                "Dados da Agenda:\n{agenda_data}\n\n"
                "Redija o sumario estruturado em portugues.",
            ),
        ])

    def run(self, triagem_data: dict, agenda_data: dict) -> dict:
        chain = self.prompt | self.llm
        raw = chain.invoke({
            "triagem_data": triagem_data,
            "agenda_data": agenda_data,
        })
        raw_text = raw.content if hasattr(raw, "content") else str(raw)
        out_check = self.output_guardrail.validate(raw_text, auto_rewrite=True)

        structured = RelatorioClinicoOutput(
            caso_simulado_id=triagem_data.get("caso_simulado_id", "PAC-SIM-001"),
            sumario_estruturado=out_check.final_output,
        )
        return {"relatorio": structured.model_dump()}