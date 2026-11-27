from typing import Any, List, Optional
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from src.guardrails.output_guardrail import OutputGuardrail
from src.tools.agenda_tools import find_available_slots, reserve_simulated_slot


class AgendaOutput(BaseModel):
    caso_simulado_id: str
    especialidade_solicitada: str
    prioridade: str
    horarios_sugeridos: List[dict] = Field(default_factory=list)
    slot_reservado: Optional[dict] = None
    resumo_agendamento: str


class AgendaAgent:
    def __init__(self, llm: Any, output_guardrail: OutputGuardrail):
        self.llm = llm
        self.output_guardrail = output_guardrail
        self.prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "Voce e o Agente de Agenda de um ambiente hospitalar simulado.\n"
                "Organize horarios e disponibilidade medica ficticia com base na "
                "especialidade sugerida e prioridade.\n"
                "NUNCA forneca diagnostico medico nem prescricao.",
            ),
            (
                "human",
                "Caso simulado: {caso_id}\n"
                "Especialidade sugerida: {especialidade}\n"
                "Prioridade: {prioridade}\n"
                "Slots disponiveis encontrados: {slots}\n"
                "Slot reservado: {reserved}\n\n"
                "Apresente de forma objetiva os horarios sugeridos para encaminhamento.",
            ),
        ])

    def run(
        self,
        caso_simulado_id: str,
        especialidade: str,
        prioridade: str = "moderada",
        auto_reserve: bool = False,
    ) -> dict:
        slots = find_available_slots(especialidade=especialidade, prioridade=prioridade)
        reserved_slot = None

        if auto_reserve and slots:
            reserved_slot = reserve_simulated_slot(
                slot_id=slots[0]["slot_id"],
                caso_simulado_id=caso_simulado_id,
            )
            slots = find_available_slots(especialidade=especialidade, prioridade=prioridade)

        chain = self.prompt | self.llm
        raw = chain.invoke({
            "caso_id": caso_simulado_id,
            "especialidade": especialidade,
            "prioridade": prioridade,
            "slots": slots[:3],
            "reserved": reserved_slot or "nenhum (apenas sugestao)",
        })
        raw_text = raw.content if hasattr(raw, "content") else str(raw)
        out_check = self.output_guardrail.validate(raw_text, auto_rewrite=True)

        structured = AgendaOutput(
            caso_simulado_id=caso_simulado_id,
            especialidade_solicitada=especialidade,
            prioridade=prioridade,
            horarios_sugeridos=slots[:3],
            slot_reservado=reserved_slot,
            resumo_agendamento=out_check.final_output,
        )
        return {"agenda": structured.model_dump()}