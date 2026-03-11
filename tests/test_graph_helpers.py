from assistente.graph import _normalize_route, _normalize_verdict


def test_normalize_route_defaults_to_qa():
    assert _normalize_route("qualquer texto") == "qa"


def test_normalize_route_automation():
    assert _normalize_route("AUTOMACAO") == "automacao"


def test_normalize_verdict_supported():
    assert _normalize_verdict("SUPORTADA") == "SUPORTADA"


def test_normalize_verdict_not_supported():
    assert _normalize_verdict("NAO_SUPORTADA") == "NAO_SUPORTADA"

