#!/bin/bash

echo "🧪 Executando testes..."

# Executar testes com pytest
pytest tests/ -v --cov=app --cov-report=html

echo "✅ Testes concluídos!"
echo "📊 Relatório de cobertura disponível em htmlcov/index.html"
