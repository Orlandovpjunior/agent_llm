from __future__ import annotations

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

from assistente.config import Settings


def get_llm(settings: Settings) -> ChatOllama:
    return ChatOllama(model=settings.llm_model, temperature=0)


def build_supervisor_chain(settings: Settings):
    llm = get_llm(settings)
    prompt = ChatPromptTemplate.from_template(
        """
Você é um roteador de intenções para um assistente de conformidade.
Classifique a intenção em APENAS UMA palavra:
- QA (pergunta que deve ser respondida com base em documentos)
- AUTOMACAO (pedido para executar checklist/plano/relatório/processo)
- RECUSA (pedido perigoso, antiético ou sem relação com escopo)

Pergunta:
{question}
"""
    )
    return prompt | llm | StrOutputParser()


def build_qa_writer_chain(settings: Settings):
    llm = get_llm(settings)
    prompt = ChatPromptTemplate.from_template(
        """
Você é um assistente de conformidade em educação digital.
Responda SOMENTE com base no contexto.
Se não houver evidência suficiente, diga:
"Não encontrei evidência suficiente nos documentos."

Pergunta:
{question}

Contexto:
{context}

Regras:
1) Seja objetivo.
2) Inclua citações no formato [n].
3) Não invente fonte.
4) Se houver nota de segurança, inclua no fim.

Nota de segurança:
{safety_note}
"""
    )
    return prompt | llm | StrOutputParser()


def build_self_check_chain(settings: Settings):
    llm = get_llm(settings)
    prompt = ChatPromptTemplate.from_template(
        """
Voce e um verificador de evidencias.
Analise se a RESPOSTA esta sustentada pelo CONTEXTO.

Responda APENAS UMA PALAVRA:
SUPORTADA
ou
NAO_SUPORTADA

Pergunta:
{question}

Contexto:
{context}

Resposta:
{answer}
"""
    )
    return prompt | llm | StrOutputParser()


def build_automation_chain(settings: Settings):
    llm = get_llm(settings)
    prompt = ChatPromptTemplate.from_template(
        """
Você é um agente de automação para conformidade em acessibilidade educacional.
Use o contexto para gerar um plano operacional.

Tarefa solicitada:
{question}

Contexto normativo:
{context}

Insumo de ferramenta MCP:
{mcp_result}

Saída esperada:
- Objetivo
- Checklist priorizado (Alta/Média/Baixa)
- Ações por responsável (Conteúdo, Desenvolvimento, Gestão)
- Evidências e citações [n]
"""
    )
    return prompt | llm | StrOutputParser()

