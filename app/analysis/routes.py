from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.core.deps import get_current_active_user
from app.analysis import models, schemas, services
from app.documents.models import Document
from app.auth.models import User

router = APIRouter(prefix="/api/v1/analysis", tags=["analysis"])
ai_service = services.AIAnalysisService()

@router.post("/", response_model=schemas.AnalysisResult)
async def create_analysis(
    analysis_data: schemas.AnalysisCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Iniciar nova análise de documento"""
    
    # Verificar se documento existe e pertence ao usuário
    document = db.query(Document).filter(
        Document.id == analysis_data.document_id,
        Document.owner_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Verificar se já existe análise em andamento
    existing_analysis = db.query(models.Analysis).filter(
        models.Analysis.document_id == analysis_data.document_id,
        models.Analysis.status.in_([
            schemas.AnalysisStatusEnum.PENDING.value,
            schemas.AnalysisStatusEnum.PROCESSING.value
        ])
    ).first()
    
    if existing_analysis:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Analysis already in progress for this document"
        )
    
    # Criar nova análise
    db_analysis = models.Analysis(
        document_id=analysis_data.document_id,
        user_id=current_user.id,
        status=schemas.AnalysisStatusEnum.PENDING.value
    )
    
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    
    # Iniciar processamento em background (passar só analysis_id)
    background_tasks.add_task(ai_service.analyze_document, db_analysis.id)
    
    return schemas.AnalysisResult.from_orm(db_analysis)

@router.get("/{analysis_id}", response_model=schemas.AnalysisResult)
def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Obter resultado de análise específica"""
    
    analysis = db.query(models.Analysis).filter(
        models.Analysis.id == analysis_id,
        models.Analysis.user_id == current_user.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    return schemas.AnalysisResult.from_orm(analysis)

@router.get("/{analysis_id}/status", response_model=schemas.AnalysisStatusOut)
def get_analysis_status(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Verificar status da análise (para polling)"""
    
    analysis = db.query(models.Analysis).filter(
        models.Analysis.id == analysis_id,
        models.Analysis.user_id == current_user.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    status_message = {
        "pending": "Análise na fila de processamento",
        "processing": "Analisando documento com IA...",
        "completed": "Análise concluída com sucesso",
        "failed": "Erro durante a análise"
    }.get(analysis.status, "Status desconhecido")
    
    return schemas.AnalysisStatusOut(
        id=analysis.id,
        status=analysis.status,
        progress_percentage=analysis.progress_percentage,
        message=status_message
    )

@router.get("/document/{document_id}", response_model=List[schemas.AnalysisResult])
def get_document_analyses(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Obter todas as análises de um documento"""
    
    # Verificar se documento pertence ao usuário
    document = db.query(Document).filter(
        Document.id == document_id,
        Document.owner_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    analyses = db.query(models.Analysis).filter(
        models.Analysis.document_id == document_id,
        models.Analysis.user_id == current_user.id
    ).order_by(models.Analysis.created_at.desc()).all()
    
    return [schemas.AnalysisResult.from_orm(analysis) for analysis in analyses]

@router.get("/", response_model=schemas.AnalysisList)
def list_analyses(
    skip: int = 0,
    limit: int = 10,
    status: Optional[schemas.AnalysisStatusEnum] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Listar análises do usuário"""
    
    query = db.query(models.Analysis).filter(models.Analysis.user_id == current_user.id)
    
    if status:
        query = query.filter(models.Analysis.status == status.value)
    
    total = query.count()
    
    analyses = query.order_by(models.Analysis.created_at.desc()).offset(skip).limit(limit).all()
    
    return schemas.AnalysisList(
        analyses=[schemas.AnalysisResult.from_orm(analysis) for analysis in analyses],
        total=total,
        page=skip // limit + 1,
        per_page=limit
    )