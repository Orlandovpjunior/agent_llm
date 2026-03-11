from __future__ import annotations


def build_safety_note(question: str) -> str:
    lowered = question.lower()
    if "jurídico" in lowered or "legal" in lowered or "lei" in lowered:
        return "Este conteúdo é informativo e não substitui orientação jurídica oficial."
    return (
        "Este conteúdo é informativo e não substitui orientação oficial da instituição "
        "ou dos órgãos reguladores."
    )

