from celery import Celery
from app.config import settings

# Criar instância do Celery com valores seguros caso variáveis não estejam configuradas
broker_url = getattr(settings, "CELERY_BROKER_URL", "redis://localhost:6379/0")
backend_url = getattr(settings, "CELERY_RESULT_BACKEND", broker_url)

celery_app = Celery(
    "assistente_juridico",
    broker=broker_url,
    backend=backend_url,
    include=["app.analysis.tasks"]
)

# Configuração
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)
