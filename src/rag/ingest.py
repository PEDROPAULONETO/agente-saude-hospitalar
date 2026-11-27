from pathlib import Path
from typing import Any, List

from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

PROJECT_ROOT = Path(__file__).resolve().parents[2]
PROTOCOLOS_DIR = PROJECT_ROOT / "data" / "protocolos_hospitalares"


def load_protocol_documents(directory: Path = PROTOCOLOS_DIR) -> List[Document]:
    if not directory.is_absolute():
        directory = PROJECT_ROOT / directory
    if not directory.exists():
        raise FileNotFoundError(f"Diretorio de protocolos nao encontrado: {directory}")

    docs: List[Document] = []
    for file_path in sorted(directory.glob("*.md")):
        docs.append(Document(
            page_content=file_path.read_text(encoding="utf-8"),
            metadata={
                "source_file": file_path.name,
                "doc_type": "protocolo_interno_hospitalar",
                "allowed_scope": "hospital_internal_only",
            },
        ))

    if not docs:
        raise ValueError(f"Nenhum protocolo (.md) encontrado em {directory}")
    return docs


def build_vectorstore(
    docs: List[Document],
    embeddings: Any,
    chunk_size: int = 700,
    chunk_overlap: int = 120,
) -> InMemoryVectorStore:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n## ", "\n### ", "\n\n", "\n", " "],
    )
    chunks = splitter.split_documents(docs)

    return InMemoryVectorStore.from_documents(chunks, embeddings)


if __name__ == "__main__":
    documents = load_protocol_documents()
    print(f"Vectorstore construido com {len(documents)} protocolos.")