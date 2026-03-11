from __future__ import annotations

import argparse
import json
import mimetypes
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen


DEFAULT_TIMEOUT_SECONDS = 30
DEFAULT_RETRIES = 2
USER_AGENT = "agent-llm-corpus-downloader/1.0"


@dataclass
class Source:
    name: str
    url: str
    filename: str | None = None
    enabled: bool = True


def _slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower())
    return cleaned.strip("-") or "documento"


def _guess_filename(source: Source, content_type: str | None) -> str:
    if source.filename:
        return source.filename

    parsed = urlparse(source.url)
    candidate = Path(parsed.path).name
    if candidate and "." in candidate:
        return candidate

    suffix = ".pdf"
    if content_type:
        guessed = mimetypes.guess_extension(content_type.split(";")[0].strip())
        if guessed:
            suffix = guessed
    return f"{_slugify(source.name)}{suffix}"


def _load_sources(path: Path) -> list[Source]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError("O arquivo de fontes deve conter uma lista JSON.")

    sources: list[Source] = []
    for row in payload:
        if not isinstance(row, dict):
            continue
        sources.append(
            Source(
                name=str(row.get("name", "fonte-sem-nome")),
                url=str(row.get("url", "")),
                filename=row.get("filename"),
                enabled=bool(row.get("enabled", True)),
            )
        )
    return sources


def _download_with_retry(
    source: Source,
    output_dir: Path,
    timeout: int,
    retries: int,
    only_pdf: bool,
) -> tuple[bool, str]:
    for attempt in range(retries + 1):
        try:
            req = Request(source.url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=timeout) as response:
                content_type = response.headers.get("Content-Type", "")
                filename = _guess_filename(source, content_type)
                out_path = output_dir / filename

                if only_pdf and not filename.lower().endswith(".pdf"):
                    return False, f"ignorado (nao-PDF por extensao): {source.url}"

                data = response.read()
                if not data:
                    return False, f"falhou (vazio): {source.url}"

                if only_pdf:
                    is_pdf = content_type.lower().startswith("application/pdf") or data.startswith(
                        b"%PDF-"
                    )
                    if not is_pdf:
                        return False, f"ignorado (conteudo nao parece PDF): {source.url}"

                out_path.write_bytes(data)
                return True, f"ok -> {out_path.name}"
        except (HTTPError, URLError, TimeoutError) as exc:
            if attempt == retries:
                return False, f"falhou ({exc.__class__.__name__}): {source.url}"
            time.sleep(1.2 * (attempt + 1))
    return False, f"falhou (erro desconhecido): {source.url}"


def run(
    sources_path: Path,
    output_dir: Path,
    timeout: int,
    retries: int,
    only_pdf: bool,
) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    sources = _load_sources(sources_path)
    enabled_sources = [src for src in sources if src.enabled and src.url]

    results: list[dict[str, Any]] = []
    success_count = 0

    for src in enabled_sources:
        ok, message = _download_with_retry(
            source=src,
            output_dir=output_dir,
            timeout=timeout,
            retries=retries,
            only_pdf=only_pdf,
        )
        results.append({"name": src.name, "url": src.url, "ok": ok, "message": message})
        if ok:
            success_count += 1

    return {
        "total": len(enabled_sources),
        "success": success_count,
        "fail": len(enabled_sources) - success_count,
        "results": results,
        "output_dir": str(output_dir),
    }


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    default_sources = root / "ingest" / "corpus_sources.json"
    default_output = root / "backend" / "rag" / "data"

    parser = argparse.ArgumentParser(
        description="Baixa corpus da web para pasta local de ingestao."
    )
    parser.add_argument("--sources", type=Path, default=default_sources)
    parser.add_argument("--output-dir", type=Path, default=default_output)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)
    parser.add_argument("--retries", type=int, default=DEFAULT_RETRIES)
    parser.add_argument(
        "--allow-non-pdf",
        action="store_true",
        help="Permite baixar arquivos nao-PDF.",
    )
    args = parser.parse_args()

    summary = run(
        sources_path=args.sources,
        output_dir=args.output_dir,
        timeout=args.timeout,
        retries=args.retries,
        only_pdf=not args.allow_non_pdf,
    )

    print("Download concluido.")
    print(
        f"Total={summary['total']} Sucesso={summary['success']} Falhas={summary['fail']}"
    )
    print("Destino:", summary["output_dir"])
    for item in summary["results"]:
        marker = "[OK]" if item["ok"] else "[ERRO]"
        print(f"{marker} {item['name']}: {item['message']}")


if __name__ == "__main__":
    main()

