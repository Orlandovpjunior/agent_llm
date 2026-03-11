from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from assistente.config import get_settings
from assistente.graph import run_assistant


def _render_sources(sources: list[dict]) -> None:
    st.subheader("Fontes e citacoes")
    for item in sources:
        citation_id = item.get("citation_id", "?")
        source_file = item.get("source_file", "desconhecido")
        page = item.get("page", "?")
        snippet = item.get("snippet", "")
        st.markdown(f"**[{citation_id}]** `{source_file}` — pagina `{page}`")
        if snippet:
            st.caption(snippet)
        with st.expander(f"Metadados da citacao [{citation_id}]"):
            st.json(item.get("metadata", {}))


st.set_page_config(page_title="Copiloto de Conformidade", layout="wide")
st.title("Copiloto de Conformidade em Acessibilidade Educacional")
st.caption("RAG + Reranqueamento + LangGraph + Self-check")

question = st.text_area(
    "Digite uma pergunta ou solicite uma automação",
    placeholder="Ex.: Gere um checklist de prioridade para adequar um AVA às normas de acessibilidade.",
    height=140,
)

if st.button("Executar", type="primary"):
    if not question.strip():
        st.warning("Informe uma pergunta para continuar.")
    else:
        settings = get_settings()
        with st.spinner("Executando fluxo agêntico..."):
            result = run_assistant(question, settings)

        st.subheader("Resposta")
        st.write(result["answer"])

        c1, c2 = st.columns(2)
        c1.metric("Status", result["status"])
        c2.metric("Self-check", result["self_check"])

        if result["sources"]:
            _render_sources(result["sources"])
        else:
            st.info("Sem fontes recuperadas.")

