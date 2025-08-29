from celery import current_app
from sqlalchemy.orm import sessionmaker
from app.database import engine
from app.analysis.services import AIAnalysisService
import logging

logger = logging.getLogger(__name__)

# Criar session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@current_app.task(bind=True, autoretry_for=(Exception,), retry_kwargs={'max_retries': 3, 'countdown': 60})
def analyze_document_task(self, analysis_id: int):
    """Task para análise assíncrona de documento"""
    
    db = SessionLocal()
    try:
        ai_service = AIAnalysisService()
        # Note: Esta função precisa ser adaptada para não usar async/await no Celery
        # Em produção, você adaptaria o AIAnalysisService para ser síncrono ou usar asyncio.run()
        logger.info(f"Iniciando análise assíncrona para analysis_id: {analysis_id}")
        
        # Placeholder para implementação real
        # Em uma implementação real, você refatoraria o AIAnalysisService
        # para ter versões síncronas dos métodos ou usar asyncio.run()
        
        return {"status": "completed", "analysis_id": analysis_id}
        
    except Exception as e:
        logger.error(f"Erro na análise {analysis_id}: {str(e)}")
        raise
    finally:
        db.close()
