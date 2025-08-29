#!/bin/bash

echo "🏗️  Configurando Assistente Jurídico IA Backend..."

# Criar .env se não existir
if [ ! -f .env ]; then
    echo "📝 Criando arquivo .env..."
    cp .env.example .env
    echo "⚠️  Por favor, configure as variáveis no arquivo .env"
fi

# Criar diretórios necessários
echo "📁 Criando diretórios..."
mkdir -p uploads
mkdir -p logs

# Instalar dependências
echo "📦 Instalando dependências..."
pip install -r requirements.txt

# Configurar pre-commit (opcional)
echo "🔧 Configurando pre-commit hooks..."
pip install pre-commit
pre-commit install

echo "✅ Setup concluído!"
echo ""
echo "🚀 Próximos passos:"
echo "1. Configure as variáveis no arquivo .env"
echo "2. Execute: docker-compose up -d (para bancos)"
echo "3. Execute: alembic upgrade head (para migrations)"
echo "4. Execute: uvicorn app.main:app --reload"
