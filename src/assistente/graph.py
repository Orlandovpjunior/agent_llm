from __future__ import annotations

from typing import Any, Literal, TypedDict

from langgraph.graph import END, StateGraph

from assistente.automation import build_safety_note
from assistente.chains import (
    build_automation_chain,
    build_qa_writer_chain,
    build_self_check_chain,
    build_supervisor_chain,
)
from assistente.config import Settings
from assistente.mcp_tools import run_mcp_checklist
from assistente.retrieval import (
    format_docs,
    retrieve_with_optional_rerank,
    serialize_docs_for_ui,
)


class GraphState(TypedDict, total=False):
    question: str
    route: Literal["qa", "automacao", "recusa"]
    context: str
    docs: list[dict[str, Any]]
    safety_note: str
    draft_answer: str
    answer: str
    self_check: Literal["SUPORTADA", "NAO_SUPORTADA"]
    retries: int
    status: str
    mcp_result: str


def _normalize_route(raw: str) -> Literal["qa", "automacao", "recusa"]:
    upper = raw.strip().upper()
    if "AUTOMACAO" in upper:
        return "automacao"
    if "RECUSA" in upper:
        return "recusa"
    return "qa"


def _normalize_verdict(raw: str) -> Literal["SUPORTADA", "NAO_SUPORTADA"]:
    upper = raw.strip().upper()
    if "NAO_SUPORTADA" in upper:
        return "NAO_SUPORTADA"
    if "SUPORTADA" in upper:
        return "SUPORTADA"
    return "NAO_SUPORTADA"


def build_graph(settings: Settings):
    supervisor_chain = build_supervisor_chain(settings)
    qa_writer_chain = build_qa_writer_chain(settings)
    self_check_chain = build_self_check_chain(settings)
    automation_chain = build_automation_chain(settings)

    def supervisor_node(state: GraphState) -> GraphState:
        question = state["question"]
        route_raw = supervisor_chain.invoke({"question": question})
        return {"route": _normalize_route(route_raw), "retries": 0}

    def retrieve_node(state: GraphState) -> GraphState:
        question = state["question"]
        docs = retrieve_with_optional_rerank(question, settings=settings, k=settings.default_k)
        return {
            "context": format_docs(docs),
            "docs": serialize_docs_for_ui(docs),
        }

    def retrieve_retry_node(state: GraphState) -> GraphState:
        question = state["question"]
        docs = retrieve_with_optional_rerank(
            question, settings=settings, k=settings.default_k + 3
        )
        return {
            "context": format_docs(docs),
            "docs": serialize_docs_for_ui(docs),
            "retries": 1,
        }

    def safety_node(state: GraphState) -> GraphState:
        return {"safety_note": build_safety_note(state["question"])}

    def qa_writer_node(state: GraphState) -> GraphState:
        answer = qa_writer_chain.invoke(
            {
                "question": state["question"],
                "context": state.get("context", ""),
                "safety_note": state.get("safety_note", ""),
            }
        )
        return {"draft_answer": answer}

    def automation_node(state: GraphState) -> GraphState:
        docs = retrieve_with_optional_rerank(
            f"Normas de acessibilidade para: {state['question']}",
            settings=settings,
            k=settings.default_k,
        )
        context = format_docs(docs)
        mcp_payload = run_mcp_checklist(state["question"], context, settings)
        mcp_result = str(mcp_payload)
        safety_note = build_safety_note(state["question"])
        draft = automation_chain.invoke(
            {
                "question": state["question"],
                "context": context,
                "mcp_result": mcp_result,
            }
        )
        return {
            "context": context,
            "docs": serialize_docs_for_ui(docs),
            "draft_answer": draft,
            "mcp_result": mcp_result,
            "safety_note": safety_note,
        }

    def self_check_node(state: GraphState) -> GraphState:
        verdict_raw = self_check_chain.invoke(
            {
                "question": state["question"],
                "context": state.get("context", ""),
                "answer": state.get("draft_answer", ""),
            }
        )
        verdict = _normalize_verdict(verdict_raw)
        return {"self_check": verdict}

    def finalize_node(state: GraphState) -> GraphState:
        return {"answer": state.get("draft_answer", ""), "status": "ok"}

    def refuse_node(state: GraphState) -> GraphState:
        return {
            "answer": "Nao encontrei evidencia suficiente nos documentos para responder com seguranca.",
            "status": "recusa_por_falta_de_evidencia",
        }

    graph = StateGraph(GraphState)
    graph.add_node("supervisor", supervisor_node)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("retrieve_retry", retrieve_retry_node)
    graph.add_node("safety", safety_node)
    graph.add_node("qa_writer", qa_writer_node)
    graph.add_node("automation", automation_node)
    graph.add_node("self_check", self_check_node)
    graph.add_node("finalize", finalize_node)
    graph.add_node("refuse", refuse_node)

    graph.set_entry_point("supervisor")

    graph.add_conditional_edges(
        "supervisor",
        lambda s: s["route"],
        {
            "qa": "retrieve",
            "automacao": "automation",
            "recusa": "refuse",
        },
    )

    graph.add_edge("retrieve", "safety")
    graph.add_edge("safety", "qa_writer")
    graph.add_edge("qa_writer", "self_check")
    graph.add_edge("automation", "self_check")

    def self_check_route(state: GraphState) -> str:
        if state.get("self_check") == "SUPORTADA":
            return "finalize"
        if state.get("retries", 0) >= 1:
            return "refuse"
        return "retry"

    graph.add_conditional_edges(
        "self_check",
        self_check_route,
        {
            "finalize": "finalize",
            "retry": "retrieve_retry",
            "refuse": "refuse",
        },
    )
    graph.add_edge("retrieve_retry", "qa_writer")
    graph.add_edge("finalize", END)
    graph.add_edge("refuse", END)

    return graph.compile()


def run_assistant(question: str, settings: Settings) -> dict[str, Any]:
    app = build_graph(settings)
    result = app.invoke({"question": question})
    return {
        "status": result.get("status", "erro"),
        "answer": result.get("answer", ""),
        "self_check": result.get("self_check", "NAO_SUPORTADA"),
        "sources": result.get("docs", []),
    }

