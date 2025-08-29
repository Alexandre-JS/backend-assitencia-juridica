#!/bin/bash

echo "🗃️  Executando migrações do banco de dados..."

# Gerar migration se necessário
if [ "$1" == "create" ]; then
    shift
    MESSAGE=${1:-"Auto migration"}
    echo "📝 Criando nova migration: $MESSAGE"
    alembic revision --autogenerate -m "$MESSAGE"
fi

# Aplicar migrations
echo "⬆️  Aplicando migrations..."
alembic upgrade head

echo "✅ Migrações concluídas!"
