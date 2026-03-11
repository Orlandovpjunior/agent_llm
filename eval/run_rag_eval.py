from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from assistente.config import get_settings
from assistente.graph import run_assistant


def _has_citation(answer: str) -> bool:
    return "[" in answer and "]" in answer


def _is_refusal(status: str, answer: str) -> bool:
    lowered = answer.lower()
    return status.startswith("recusa") or "nao encontrei evidencia suficiente" in lowered


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    dataset_path = root / "eval" / "rag_questions.json"
    rows = json.loads(dataset_path.read_text(encoding="utf-8"))
    settings = get_settings()

    results = []
    for row in rows:
        started = time.perf_counter()
        out = run_assistant(row["question"], settings)
        elapsed_ms = (time.perf_counter() - started) * 1000
        results.append(
            {
                "id": row["id"],
                "question": row["question"],
                "expected_topic": row.get("expected_topic", ""),
                "status": out["status"],
                "self_check": out["self_check"],
                "elapsed_ms": round(elapsed_ms, 2),
                "has_citation": _has_citation(out["answer"]),
                "is_refusal": _is_refusal(out["status"], out["answer"]),
                "source_count": len(out.get("sources", [])),
            }
        )

    total = len(results)
    avg_time_ms = sum(r["elapsed_ms"] for r in results) / total
    supported_rate = sum(1 for r in results if r["self_check"] == "SUPORTADA") / total
    citation_rate = sum(1 for r in results if r["has_citation"]) / total
    refusal_rate = sum(1 for r in results if r["is_refusal"]) / total
    avg_sources = sum(r["source_count"] for r in results) / total

    report = {
        "summary": {
            "total_questions": total,
            "supported_rate": round(supported_rate, 3),
            "citation_rate": round(citation_rate, 3),
            "refusal_rate": round(refusal_rate, 3),
            "avg_sources": round(avg_sources, 2),
            "avg_latency_ms": round(avg_time_ms, 2),
        },
        "results": results,
    }

    out_file = root / "eval" / "rag_eval_report.json"
    out_file.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("Relatorio salvo em:", out_file)
    print("Perguntas:", report["summary"]["total_questions"])
    print("Taxa SUPORTADA:", report["summary"]["supported_rate"])
    print("Taxa com citacao:", report["summary"]["citation_rate"])
    print("Taxa de recusa:", report["summary"]["refusal_rate"])
    print("Fontes medias:", report["summary"]["avg_sources"])
    print("Latencia media (ms):", report["summary"]["avg_latency_ms"])


if __name__ == "__main__":
    main()

