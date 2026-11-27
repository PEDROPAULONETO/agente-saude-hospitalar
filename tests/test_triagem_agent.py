import unittest

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from src.agents.triagem_agent import TriagemAgent
from src.guardrails.input_guardrail import InputGuardrail
from src.guardrails.output_guardrail import OutputGuardrail


class FixedRetriever:
    def retrieve_protocols(self, query: str) -> dict:
        return {
            "has_protocol_match": True,
            "citations": ["prot_01_acolhimento_triagem.md"],
            "context": "Protocolo interno de acolhimento.",
        }


class TriagemAgentPriorityTests(unittest.TestCase):
    def _run_triage(self, response_text: str) -> dict:
        llm = RunnableLambda(lambda _: AIMessage(content=response_text))
        agent = TriagemAgent(
            llm=llm,
            retriever=FixedRetriever(),
            input_guardrail=InputGuardrail(),
            output_guardrail=OutputGuardrail(),
        )
        return agent.run("Caso simulado: dor lombar moderada ha 3 dias.")

    def test_moderate_or_subacute_symptoms_are_not_classified_as_high(self):
        result = self._run_triage(
            "Os sintomas lombares se enquadram na categoria de sintomas moderados "
            "ou subagudos; prioridade alta nao indicada. Recomenda-se avaliacao no "
            "mesmo dia ou agendamento prioritario com Ortopedia."
        )

        self.assertEqual(result["triagem"]["prioridade_sugerida"], "moderada")
        self.assertEqual(result["triagem"]["especialidade_encaminhamento"], "Ortopedia")

    def test_immediate_referral_is_classified_as_high(self):
        result = self._run_triage(
            "Encaminhamento para avaliacao imediata no pronto atendimento."
        )

        self.assertEqual(result["triagem"]["prioridade_sugerida"], "alta")
