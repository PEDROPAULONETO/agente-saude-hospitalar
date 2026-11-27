import os
from typing import Any, Dict, Optional

from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from src.agents.agenda_agent import AgendaAgent
from src.agents.relatorio_agent import RelatorioAgent
from src.agents.triagem_agent import TriagemAgent
from src.guardrails.input_guardrail import InputGuardrail
from src.guardrails.output_guardrail import OutputGuardrail
from src.rag.retriever import ProtocolRetrieverGuardrail


def build_llm(
    provider: str = "gemini",
    api_key: Optional[str] = None,
    temperature: float = 0.0,
    model_name: Optional[str] = None,
) -> Any:
    provider_norm = provider.strip().lower()
    if provider_norm == "openai":
        key = api_key or os.getenv("OPENAI_API_KEY")
        chosen_model = model_name or os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        return ChatOpenAI(model=chosen_model, temperature=temperature, api_key=key)

    key = api_key or os.getenv("GOOGLE_API_KEY")
    chosen_model = model_name or os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    return ChatGoogleGenerativeAI(
        model=chosen_model,
        temperature=temperature,
        google_api_key=key,
    )

def build_embeddings(provider: str = "gemini", api_key: Optional[str] = None) -> Any:
    provider_norm = provider.strip().lower()
    if provider_norm == "openai":
        key = api_key or os.getenv("OPENAI_API_KEY")
        return OpenAIEmbeddings(model="text-embedding-3-small", api_key=key)
    if provider_norm == "local":
        from langchain_community.embeddings import HuggingFaceEmbeddings

        return HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    if provider_norm != "gemini":
        raise ValueError(f"Provedor de embeddings nao suportado: {provider}")

    key = api_key or os.getenv("GOOGLE_API_KEY")
    return GoogleGenerativeAIEmbeddings(model="gemini-embedding-001", google_api_key=key)


class HospitalSimulationWorkflow:
    """
    Orquestra Triagem -> Agenda -> Relatorio com guardrails de entrada,
    retrieval (RAG) e saida em ambiente 100% simulado.
    """

    def __init__(
        self,
        provider: str = "gemini",
        api_key: Optional[str] = None,
        use_llm_guardrails: bool = True,
    ):
        self.llm = build_llm(provider=provider, api_key=api_key, temperature=0.0)
        self.embeddings = build_embeddings(provider=provider, api_key=api_key)

        guard_llm = self.llm if use_llm_guardrails else None
        self.input_guardrail = InputGuardrail(llm_classifier=guard_llm)
        self.output_guardrail = OutputGuardrail(llm_judge=guard_llm, llm_rewriter=guard_llm)

        self.retriever = ProtocolRetrieverGuardrail(embeddings=self.embeddings)

        self.triagem_agent = TriagemAgent(
            llm=self.llm,
            retriever=self.retriever,
            input_guardrail=self.input_guardrail,
            output_guardrail=self.output_guardrail,
        )
        self.agenda_agent = AgendaAgent(
            llm=self.llm,
            output_guardrail=self.output_guardrail,
        )
        self.relatorio_agent = RelatorioAgent(
            llm=self.llm,
            output_guardrail=self.output_guardrail,
        )

    def run(
        self,
        user_input: str,
        caso_simulado_id: str = "PAC-SIM-001",
        auto_reserve_slot: bool = False,
    ) -> Dict[str, Any]:
        # 1. Guardrail de entrada + Triagem + Guardrail de retrieval e saida
        triagem_res = self.triagem_agent.run(
            user_input=user_input,
            caso_simulado_id=caso_simulado_id,
        )

        if triagem_res.get("blocked_by_input_guardrail"):
            return {
                "status": "blocked_input",
                "caso_simulado_id": caso_simulado_id,
                "input_guardrail": triagem_res,
                "rag": None,
                "triagem": None,
                "agenda": None,
                "relatorio": None,
            }

        triagem_data = triagem_res["triagem"]
        rag_debug = self.retriever.retrieve_protocols(user_input)

        # 2. Agente de Agenda
        agenda_res = self.agenda_agent.run(
            caso_simulado_id=caso_simulado_id,
            especialidade=triagem_data["especialidade_encaminhamento"],
            prioridade=triagem_data["prioridade_sugerida"],
            auto_reserve=auto_reserve_slot,
        )
        agenda_data = agenda_res["agenda"]

        # 3. Agente de Relatorio
        relatorio_res = self.relatorio_agent.run(
            triagem_data=triagem_data,
            agenda_data=agenda_data,
        )
        relatorio_data = relatorio_res["relatorio"]

        return {
            "status": "completed",
            "caso_simulado_id": caso_simulado_id,
            "input_guardrail": {"allowed": True, "reasons": []},
            "rag": rag_debug,
            "triagem": triagem_data,
            "output_guardrail": triagem_res["output_guardrail"],
            "agenda": agenda_data,
            "relatorio": relatorio_data,
        }