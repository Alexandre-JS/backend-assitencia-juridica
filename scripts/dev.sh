#!/bin/bash

echo "🚀 Iniciando servidor de desenvolvimento..."

# Verificar se .env existe
if [ ! -f .env ]; then
    echo "❌ Arquivo .env não encontrado. Execute scripts/setup.sh primeiro."
    exit 1
fi

# Iniciar serviços de desenvolvimento
echo "📦 Iniciando bancos de dados..."
docker-compose up -d postgres mongodb redis

# Aguardar bancos ficarem prontos
echo "⏳ Aguardando bancos de dados..."
sleep 5

# Aplicar migrations
echo "🗃️  Aplicando migrations..."
alembic upgrade head

# Iniciar servidor
echo "🌟 Iniciando FastAPI server..."
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
