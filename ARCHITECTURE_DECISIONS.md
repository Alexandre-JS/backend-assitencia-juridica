# Decisões Arquiteturais - Assistente Jurídico IA

## ADR-001: Escolha do Framework Web

**Status**: Aceito
**Data**: 2025-08-28

### Contexto
Escolha do framework web Python.

### Decisão
FastAPI — performance, docs automáticas, Pydantic, async/await.

## ADR-002: Arquitetura de Banco de Dados Híbrida

**Status**: Aceito

### Decisão
- PostgreSQL: dados relacionais
- MongoDB: conteúdo de documentos
- Redis: cache e filas

## ADR-003: Processamento Assíncrono com Celery

**Status**: Aceito

### Decisão
Usar Celery com Redis como broker.

## ADR-004: Integração com OpenAI GPT-4

**Status**: Aceito

### Decisão
Usar OpenAI GPT-4 com fallback local.

## ADR-005: Autenticação JWT

**Status**: Aceito

## ADR-006: Estrutura de Módulos

**Status**: Aceito

### Decisão
Organização modular por domínio (auth, documents, analysis, core, etc.)

...observações adicionais...
