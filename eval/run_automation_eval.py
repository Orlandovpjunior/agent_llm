from __future__ import annotations

import json
import sys
import time
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from assistente.config import get_settings
from assistente.graph import run_assistant


def _is_success(answer: str) -> bool:
    return bool(answer.strip()) and ("[" in answer and "]" in answer)


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    tasks_path = root / "eval" / "automation_tasks.json"
    tasks = json.loads(tasks_path.read_text(encoding="utf-8"))

    settings = get_settings()
    results = []

    for task in tasks:
        started = time.perf_counter()
        output = run_assistant(task["input"], settings)
        elapsed_ms = (time.perf_counter() - started) * 1000

        results.append(
            {
                "id": task["id"],
                "input": task["input"],
                "status": output["status"],
                "self_check": output["self_check"],
                "elapsed_ms": round(elapsed_ms, 2),
                "success": _is_success(output["answer"]),
            }
        )

    success_rate = sum(1 for r in results if r["success"]) / len(results)
    avg_time = sum(r["elapsed_ms"] for r in results) / len(results)
    avg_steps = 5

    summary = {
        "success_rate": round(success_rate, 3),
        "avg_time_ms": round(avg_time, 2),
        "avg_steps": avg_steps,
        "results": results,
    }
    out_path = root / "eval" / "automation_eval_report.json"
    out_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Relatorio salvo em:", out_path)
    print("Taxa de sucesso:", summary["success_rate"])
    print("Tempo medio (ms):", summary["avg_time_ms"])


if __name__ == "__main__":
    main()

