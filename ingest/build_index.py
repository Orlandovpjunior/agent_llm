from __future__ import annotations

import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "src"))

from assistente.config import get_settings
from assistente.retrieval import build_vectorstore


def main() -> None:
    settings = get_settings()
    settings.persist_dir.mkdir(parents=True, exist_ok=True)
    build_vectorstore(settings)
    print("Indice vetorial atualizado em:", settings.persist_dir)


if __name__ == "__main__":
    main()

