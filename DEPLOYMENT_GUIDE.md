# Guia de Deploy - Assistente Jurídico IA

## Pré-requisitos

- Python 3.11+
- PostgreSQL 15+
- MongoDB 7+
- Redis 7+
- Docker & Docker Compose (opcional)

## Deploy com Docker (Recomendado)

### 1. Clonar e Configurar

```bash
git clone <repository>
cd assistente-juridico-backend
cp .env.example .env
# Editar .env com suas configurações
```

### 2. Iniciar com Docker Compose

```bash
# Iniciar todos os serviços
docker-compose up -d

# Verificar logs
docker-compose logs -f backend

# Executar migrações
docker-compose exec backend alembic upgrade head

# Criar usuário admin
docker-compose exec backend python manage.py create_superuser
```

### 3. Popular Dados Iniciais

```bash
# Popular regras legais
docker-compose exec backend python manage.py populate_rules

# Testar IA (opcional)
docker-compose exec backend python manage.py test_ai
```

## Deploy Manual

### 1. Instalar Dependências

```bash
pip install -r requirements.txt
```

### 2. Configurar Bancos de Dados

```bash
# PostgreSQL
sudo -u postgres createdb assistente_juridico

# Configurar .env com strings de conexão
```

### 3. Executar Migrações

```bash
alembic upgrade head
```

### 4. Inicializar Dados

```bash
python manage.py populate_rules
python manage.py create_superuser
```

### 5. Iniciar Serviços

```bash
# API
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Worker Celery (em outro terminal)
celery -A app.celery_app worker --loglevel=info
```

## Notas de Produção

- Configure HTTPS e reverse proxy (nginx/Traefik).
- Certifique-se de variáveis de ambiente sensíveis (SECRET_KEY, DB passwords, OPENAI_API_KEY).
- Ajuste client_max_body_size no nginx conforme limite de upload (ex.: 10M).
