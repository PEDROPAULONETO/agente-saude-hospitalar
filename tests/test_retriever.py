import unittest
from unittest.mock import patch

from langchain_core.embeddings import Embeddings
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from src.graph.workflow import HospitalSimulationWorkflow, build_embeddings
from src.rag.retriever import ProtocolRetrieverGuardrail


class FixedEmbeddings(Embeddings):
    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [[1.0, 0.0] for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return [1.0, 0.0] if text else [0.0, 1.0]


class ProtocolRetrieverTests(unittest.TestCase):
    def test_gemini_embeddings_use_a_supported_model(self):
        with patch("src.graph.workflow.GoogleGenerativeAIEmbeddings") as embeddings_class:
            build_embeddings(provider="gemini", api_key="test-key")

        embeddings_class.assert_called_once_with(
            model="gemini-embedding-001",
            google_api_key="test-key",
        )

    def test_builds_from_local_protocols(self):
        retriever = ProtocolRetrieverGuardrail(
            embeddings=FixedEmbeddings(),
            min_similarity_score=0.0,
        )

        result = retriever.retrieve_protocols("dor toracica e falta de ar")

        self.assertTrue(result["has_protocol_match"])
        self.assertEqual(result["citations"], ["prot_01_acolhimento_triagem.md"])
        self.assertIn("Dor toracica intensa", result["context"])

    def test_workflow_runs_without_external_services_when_stubbed(self):
        llm = RunnableLambda(
            lambda _: AIMessage(
                content=(
                    "Encaminhamento para Ortopedia com prioridade moderada. "
                    "Recomenda-se avaliacao presencial."
                )
            )
        )
        embeddings = FixedEmbeddings()

        with (
            patch("src.graph.workflow.build_llm", return_value=llm),
            patch("src.graph.workflow.build_embeddings", return_value=embeddings),
        ):
            workflow = HospitalSimulationWorkflow(use_llm_guardrails=False)
            result = workflow.run(
                user_input="Caso simulado: dor lombar moderada ha 3 dias.",
            )

        self.assertEqual(result["status"], "completed")
        self.assertTrue(result["rag"]["has_protocol_match"])
        self.assertEqual(result["triagem"]["especialidade_encaminhamento"], "Ortopedia")
