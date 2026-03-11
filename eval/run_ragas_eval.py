from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from assistente.config import get_settings
from assistente.graph import run_assistant


def _load_questions(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    questions_path = root / "eval" / "rag_questions.json"
    out_path = root / "eval" / "ragas_report.json"

    rows = _load_questions(questions_path)
    settings = get_settings()

    raw = []
    for row in rows:
        out = run_assistant(row["question"], settings)
        contexts = [s.get("snippet", "") for s in out.get("sources", []) if s.get("snippet")]
        raw.append(
            {
                "question": row["question"],
                "answer": out.get("answer", ""),
                "contexts": contexts,
                "ground_truth": row.get("expected_topic", ""),
                "status": out.get("status", ""),
                "self_check": out.get("self_check", ""),
            }
        )

    report: dict = {
        "engine": "ragas",
        "skipped": False,
        "summary": {},
        "details": {},
    }

    try:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import (
            answer_relevancy,
            context_precision,
            context_recall,
            faithfulness,
        )

        dataset = Dataset.from_list(raw)
        results = evaluate(
            dataset=dataset,
            metrics=[context_precision, context_recall, faithfulness, answer_relevancy],
        )
        report["summary"] = results.to_dict()
        report["details"] = {"samples": len(raw)}
    except Exception as exc:  # pragma: no cover
        report["skipped"] = True
        report["summary"] = {
            "reason": "Falha ao executar RAGAS neste ambiente.",
            "error": str(exc),
        }
        report["details"] = {"traceback": traceback.format_exc(), "samples": len(raw)}

    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Relatorio RAGAS salvo em:", out_path)
    if report["skipped"]:
        print("RAGAS nao executado. Veja o motivo no arquivo de relatorio.")
    else:
        print("RAGAS executado com sucesso.")


if __name__ == "__main__":
    main()

