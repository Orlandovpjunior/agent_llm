from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    project_root: Path
    data_dir: Path
    persist_dir: Path
    collection_name: str
    embedding_model: str
    llm_model: str
    default_k: int
    rerank_top_n: int
    cohere_api_key: str | None
    mcp_enabled: bool
    mcp_server_script: Path
    mcp_tool_allowlist: tuple[str, ...]
    mcp_logs_dir: Path


def get_settings() -> Settings:
    load_dotenv()
    project_root = Path(__file__).resolve().parents[2]
    data_dir = project_root / "backend" / "rag" / "data"
    persist_dir = project_root / "backend" / "rag" / "chroma_db"
    return Settings(
        project_root=project_root,
        data_dir=data_dir,
        persist_dir=persist_dir,
        collection_name="assistente_conformidade",
        embedding_model=os.getenv("EMBEDDING_MODEL", "BAAI/bge-m3"),
        llm_model=os.getenv("LLM_MODEL", "qwen2.5:7b"),
        default_k=int(os.getenv("RETRIEVAL_TOP_K", "8")),
        rerank_top_n=int(os.getenv("RERANK_TOP_N", "4")),
        cohere_api_key=os.getenv("COHERE_API_KEY"),
        mcp_enabled=os.getenv("MCP_ENABLED", "true").lower() == "true",
        mcp_server_script=project_root / "mcp_servers" / "checklist_server.py",
        mcp_tool_allowlist=("generate_accessibility_checklist",),
        mcp_logs_dir=project_root / "logs" / "mcp",
    )

