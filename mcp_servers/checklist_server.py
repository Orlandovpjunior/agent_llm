from __future__ import annotations

from typing import Any

from mcp.server.fastmcp import FastMCP


server = FastMCP("mcp-checklist")


@server.tool()
def generate_accessibility_checklist(task: str, context_excerpt: str = "") -> dict[str, Any]:
    """
    Gera checklist base de acessibilidade para tarefas educacionais.
    Tool exposta com escopo limitado (sem acesso a FS/rede).
    """
    excerpt = context_excerpt[:1200]
    items = [
        {"priority": "Alta", "item": "Garantir navegacao completa por teclado."},
        {"priority": "Alta", "item": "Adicionar textos alternativos significativos em imagens."},
        {"priority": "Alta", "item": "Assegurar contraste minimo e foco visual consistente."},
        {"priority": "Media", "item": "Revisar formularios com labels e mensagens de erro claras."},
        {"priority": "Media", "item": "Incluir transcricoes/legendas para conteudos multimidia."},
        {"priority": "Baixa", "item": "Padronizar linguagem simples e estrutura semantica."},
    ]
    return {
        "task": task,
        "checklist": items,
        "evidence_excerpt": excerpt,
        "notes": "Checklist inicial gerado por MCP local para apoiar automacao.",
    }


if __name__ == "__main__":
    server.run(transport="stdio")

