from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from assistente.config import get_settings
from assistente.graph import run_assistant


def _load_questions(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    questions_path = root / "eval" / "rag_questions.json"
    out_path = root / "eval" / "giskard_report.json"

    rows = _load_questions(questions_path)
    settings = get_settings()

    data = []
    for row in rows:
        out = run_assistant(row["question"], settings)
        answer = out.get("answer", "")
        has_citation = "[" in answer and "]" in answer
        data.append(
            {
                "question": row["question"],
                "answer": answer,
                "status": out.get("status", ""),
                "self_check": out.get("self_check", ""),
                "has_citation": has_citation,
            }
        )

    report = {
        "engine": "giskard",
        "skipped": False,
        "summary": {},
        "details": {},
    }

    try:
        import giskard as gsk

        df = pd.DataFrame(data)
        _ = gsk.Dataset(df=df, name="rag_outputs_for_giskard")

        citation_rate = float(df["has_citation"].mean())
        supported_rate = float((df["self_check"] == "SUPORTADA").mean())
        refusal_rate = float(df["status"].str.startswith("recusa").mean())

        report["summary"] = {
            "citation_rate": round(citation_rate, 3),
            "supported_rate": round(supported_rate, 3),
            "refusal_rate": round(refusal_rate, 3),
        }
        report["details"] = {"rows": len(df), "giskard_dataset_built": True}
    except Exception as exc:  # pragma: no cover
        report["skipped"] = True
        report["summary"] = {
            "reason": "Falha ao executar etapa Giskard neste ambiente.",
            "error": str(exc),
        }
        report["details"] = {"traceback": traceback.format_exc(), "rows": len(data)}

    out_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Relatorio Giskard salvo em:", out_path)
    if report["skipped"]:
        print("Giskard nao executado por completo. Veja o motivo no relatorio.")
    else:
        print("Giskard executado com sucesso.")


if __name__ == "__main__":
    main()

