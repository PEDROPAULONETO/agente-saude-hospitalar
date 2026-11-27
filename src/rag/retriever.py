from pathlib import Path
from typing import Any, Dict, List, Tuple

from langchain_core.documents import Document

from src.rag.ingest import PROTOCOLOS_DIR, build_vectorstore, load_protocol_documents


class ProtocolRetrieverGuardrail:
    def __init__(
        self,
        embeddings: Any,
        protocols_dir: Path = PROTOCOLOS_DIR,
        k: int = 4,
        min_similarity_score: float = 0.15,
    ):
        self.k = k
        self.min_similarity_score = min_similarity_score
        self.vectorstore = build_vectorstore(
            load_protocol_documents(protocols_dir),
            embeddings,
        )

    def retrieve_protocols(self, query: str) -> Dict[str, Any]:
        results: List[Tuple[Document, float]] = self.vectorstore.similarity_search_with_score(
            query=query,
            k=self.k,
            filter=lambda document: (
                document.metadata.get("doc_type") == "protocolo_interno_hospitalar"
                and document.metadata.get("allowed_scope") == "hospital_internal_only"
            ),
        )

        valid_items = []
        for doc, score in results:
            if score >= self.min_similarity_score:
                valid_items.append({
                    "content": doc.page_content,
                    "source_file": doc.metadata.get("source_file", "desconhecido"),
                    "score": float(score),
                })

        if not valid_items:
            return {
                "has_protocol_match": False,
                "context": "",
                "citations": [],
                "reason": (
                    "Nenhum trecho relevante encontrado nos protocolos internos e manuais "
                    "hospitalares aprovados para esta consulta."
                ),
            }

        formatted_blocks = []
        citations = []
        for idx, item in enumerate(valid_items, start=1):
            formatted_blocks.append(
                f"[Fonte {idx}: {item['source_file']}]\n{item['content']}"
            )
            if item["source_file"] not in citations:
                citations.append(item["source_file"])

        return {
            "has_protocol_match": True,
            "context": "\n\n---\n\n".join(formatted_blocks),
            "citations": citations,
            "items": valid_items,
        }


if __name__ == "__main__":
    from src.graph.workflow import build_embeddings

    retriever = ProtocolRetrieverGuardrail(build_embeddings())
    out = retriever.retrieve_protocols("dor no peito e falta de ar, qual protocolo de acolhimento?")
    print("Match:", out["has_protocol_match"])
    print("Fontes:", out["citations"])
    print(out["context"][:500])