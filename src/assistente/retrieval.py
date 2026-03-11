from __future__ import annotations

from pathlib import Path

from langchain_chroma import Chroma
from langchain_classic.retrievers.contextual_compression import ContextualCompressionRetriever
from langchain_cohere import CohereRerank
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from assistente.config import Settings


def load_documents_from_pdfs(data_dir: Path) -> list[Document]:
    pdf_files = sorted(data_dir.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(f"Nenhum PDF encontrado em {data_dir}")

    all_docs: list[Document] = []
    for pdf in pdf_files:
        pages = PyPDFLoader(str(pdf), extract_images=False).load_and_split()
        all_docs.extend(pages)
    return all_docs


def split_documents(docs: list[Document]) -> list[Document]:
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=900,
        chunk_overlap=120,
        length_function=len,
        add_start_index=True,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(docs)


def build_vectorstore(settings: Settings) -> Chroma:
    docs = load_documents_from_pdfs(settings.data_dir)
    chunks = split_documents(docs)
    embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)
    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=str(settings.persist_dir),
        collection_name=settings.collection_name,
    )


def get_vectorstore(settings: Settings) -> Chroma:
    embeddings = HuggingFaceEmbeddings(model_name=settings.embedding_model)
    return Chroma(
        collection_name=settings.collection_name,
        persist_directory=str(settings.persist_dir),
        embedding_function=embeddings,
    )


def format_docs(docs: list[Document]) -> str:
    blocks: list[str] = []
    for i, doc in enumerate(docs, start=1):
        source = Path(doc.metadata.get("source", "desconhecido")).name
        page = doc.metadata.get("page", "?")
        content = doc.page_content.replace("\n", " ").strip()
        blocks.append(f"[{i}] fonte={source} pagina={page}\n{content}")
    return "\n\n".join(blocks)


def serialize_docs_for_ui(docs: list[Document], snippet_chars: int = 320) -> list[dict]:
    items: list[dict] = []
    for i, doc in enumerate(docs, start=1):
        source = Path(doc.metadata.get("source", "desconhecido")).name
        page = doc.metadata.get("page", "?")
        snippet = doc.page_content.replace("\n", " ").strip()[:snippet_chars]
        items.append(
            {
                "citation_id": i,
                "source_file": source,
                "page": page,
                "snippet": snippet,
                "metadata": doc.metadata,
            }
        )
    return items


def retrieve_with_optional_rerank(question: str, settings: Settings, k: int | None = None) -> list[Document]:
    vectorstore = get_vectorstore(settings)
    top_k = k or settings.default_k
    naive_retriever = vectorstore.as_retriever(search_kwargs={"k": top_k})

    if not settings.cohere_api_key:
        return naive_retriever.invoke(question)

    reranker = CohereRerank(model="rerank-multilingual-v3.0", top_n=settings.rerank_top_n)
    compression_retriever = ContextualCompressionRetriever(
        base_compressor=reranker,
        base_retriever=naive_retriever,
    )
    return compression_retriever.invoke(question)

