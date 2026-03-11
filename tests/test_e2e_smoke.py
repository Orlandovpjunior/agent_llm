from __future__ import annotations

import os

import pytest

from assistente.config import get_settings
from assistente.graph import run_assistant


pytestmark = pytest.mark.skipif(
    os.getenv("RUN_E2E_SMOKE", "false").lower() != "true",
    reason="Defina RUN_E2E_SMOKE=true para rodar teste e2e.",
)


def test_qa_smoke_returns_status_and_answer() -> None:
    settings = get_settings()
    result = run_assistant(
        "Quais sao os principais objetivos do eMAG para acessibilidade digital?",
        settings,
    )
    assert result["status"] in {"ok", "ok_pos_rebusca", "recusa_por_falta_de_evidencia"}
    assert isinstance(result["answer"], str)
    assert len(result["answer"]) > 0


def test_automation_smoke_runs_without_crash() -> None:
    settings = get_settings()
    result = run_assistant(
        "Gere um checklist priorizado para adequar um AVA as normas de acessibilidade.",
        settings,
    )
    assert result["status"] in {"ok", "ok_pos_rebusca", "recusa_por_falta_de_evidencia"}
    assert isinstance(result["sources"], list)

