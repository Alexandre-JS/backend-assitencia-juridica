from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_
from typing import List, Optional
from decimal import Decimal

from app.database import get_db
from app.core.deps import get_current_active_user
from app.marketplace import models, schemas, services
from app.auth.models import User

router = APIRouter(prefix="/api/v1/marketplace", tags=["marketplace"])

# Rotas de Especialidades
@router.get("/specialties", response_model=List[schemas.LawyerSpecialty])
def get_specialties(
    db: Session = Depends(get_db),
    active_only: bool = True
):
    """Listar especialidades jurídicas"""
    
    query = db.query(models.LawyerSpecialty)
    if active_only:
        query = query.filter(models.LawyerSpecialty.is_active == True)
    
    return query.order_by(models.LawyerSpecialty.name).all()

# Rotas de Advogados
@router.post("/lawyers", response_model=schemas.LawyerProfile)
def create_lawyer_profile(
    lawyer_data: schemas.LawyerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Criar perfil de advogado"""
    
    try:
        lawyer = services.LawyerService.create_lawyer_profile(
            db, lawyer_data, current_user.id
        )
        return lawyer
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/lawyers/search", response_model=schemas.LawyerSearchResult)
def search_lawyers(
    specialty_ids: Optional[str] = Query(None, description="Comma-separated specialty IDs"),
    location: Optional[str] = None,
    min_rating: Optional[float] = Query(None, ge=1, le=5),
    max_hourly_rate: Optional[Decimal] = Query(None, ge=0),
    available_only: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Buscar advogados"""
    
    # Processar specialty_ids
    specialty_id_list = None
    if specialty_ids:
        try:
            specialty_id_list = [int(x.strip()) for x in specialty_ids.split(",")]
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid specialty IDs format"
            )
    
    result = services.LawyerService.search_lawyers(
        db=db,
        specialty_ids=specialty_id_list,
        location=location,
        min_rating=min_rating,
        max_hourly_rate=max_hourly_rate,
        available_only=available_only,
        skip=skip,
        limit=limit
    )
    
    return result

@router.get("/lawyers/{lawyer_id}", response_model=schemas.LawyerProfile)
def get_lawyer(
    lawyer_id: int,
    db: Session = Depends(get_db)
):
    """Obter perfil de advogado específico"""
    
    lawyer = db.query(models.Lawyer).options(
        joinedload(models.Lawyer.user),
        joinedload(models.Lawyer.specialties)
    ).filter(models.Lawyer.id == lawyer_id).first()
    
    if not lawyer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lawyer not found"
        )
    
    return lawyer

@router.put("/lawyers/{lawyer_id}", response_model=schemas.LawyerProfile)
def update_lawyer(
    lawyer_id: int,
    lawyer_update: schemas.LawyerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Atualizar perfil de advogado"""
    
    lawyer = db.query(models.Lawyer).filter(
        and_(
            models.Lawyer.id == lawyer_id,
            models.Lawyer.user_id == current_user.id
        )
    ).first()
    
    if not lawyer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lawyer profile not found"
        )
    
    # Atualizar campos
    update_data = lawyer_update.dict(exclude_unset=True)
    specialty_ids = update_data.pop('specialty_ids', None)
    
    for field, value in update_data.items():
        setattr(lawyer, field, value)
    
    # Atualizar especialidades se fornecidas
    if specialty_ids is not None:
        specialties = db.query(models.LawyerSpecialty).filter(
            models.LawyerSpecialty.id.in_(specialty_ids)
        ).all()
        lawyer.specialties.clear()
        lawyer.specialties.extend(specialties)
    
    db.commit()
    db.refresh(lawyer)
    
    return lawyer

# Rotas de Consultas
@router.post("/consultations", response_model=schemas.Consultation)
def create_consultation(
    consultation_data: schemas.ConsultationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Criar nova consulta"""
    
    try:
        consultation = services.ConsultationService.create_consultation(
            db, consultation_data, current_user.id
        )
        return consultation
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/consultations", response_model=schemas.ConsultationList)
def list_consultations(
    status: Optional[schemas.ConsultationStatus] = None,
    as_lawyer: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Listar consultas do usuário"""
    
    if as_lawyer:
        # Buscar como advogado
        lawyer = db.query(models.Lawyer).filter(
            models.Lawyer.user_id == current_user.id
        ).first()
        if not lawyer:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Lawyer profile not found"
            )
        
        query = db.query(models.Consultation).filter(
            models.Consultation.lawyer_id == lawyer.id
        )
    else:
        # Buscar como cliente
        query = db.query(models.Consultation).filter(
            models.Consultation.client_id == current_user.id
        )
    
    if status:
        query = query.filter(models.Consultation.status == status)
    
    total = query.count()
    
    consultations = query.order_by(
        models.Consultation.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return schemas.ConsultationList(
        consultations=consultations,
        total=total,
        page=skip // limit + 1,
        per_page=limit
    )

@router.post("/consultations/{consultation_id}/respond", response_model=schemas.Consultation)
def respond_to_consultation(
    consultation_id: int,
    response_data: schemas.ConsultationResponse,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Advogado responder à consulta"""
    
    # Verificar se usuário é advogado
    lawyer = db.query(models.Lawyer).filter(
        models.Lawyer.user_id == current_user.id
    ).first()
    
    if not lawyer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only lawyers can respond to consultations"
        )
    
    try:
        consultation = services.ConsultationService.respond_to_consultation(
            db, consultation_id, lawyer.id, response_data
        )
        return consultation
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.post("/consultations/{consultation_id}/complete", response_model=schemas.Consultation)
def complete_consultation(
    consultation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Marcar consulta como concluída"""
    
    lawyer = db.query(models.Lawyer).filter(
        models.Lawyer.user_id == current_user.id
    ).first()
    
    if not lawyer:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only lawyers can complete consultations"
        )
    
    try:
        consultation = services.ConsultationService.complete_consultation(
            db, consultation_id, lawyer.id
        )
        return consultation
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

# Rotas de Avaliações
@router.post("/consultations/{consultation_id}/review", response_model=schemas.Review)
def create_review(
    consultation_id: int,
    review_data: schemas.ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Criar avaliação para consulta"""
    
    try:
        review = services.ReviewService.create_review(
            db, consultation_id, current_user.id, review_data
        )
        return review
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/lawyers/{lawyer_id}/reviews", response_model=schemas.LawyerReviews)
def get_lawyer_reviews(
    lawyer_id: int,
    public_only: bool = True,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db)
):
    """Obter avaliações de um advogado"""
    
    # Verificar se advogado existe
    lawyer = db.query(models.Lawyer).filter(models.Lawyer.id == lawyer_id).first()
    if not lawyer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lawyer not found"
        )
    
    # Buscar reviews
    query = db.query(models.Review).filter(models.Review.lawyer_id == lawyer_id)
    if public_only:
        query = query.filter(models.Review.is_public == True)
    
    reviews = query.order_by(
        models.Review.created_at.desc()
    ).offset(skip).limit(limit).all()
    
    return schemas.LawyerReviews(
        lawyer_id=lawyer_id,
        reviews=reviews,
        average_rating=lawyer.rating or 0.0,
        total_reviews=lawyer.total_reviews
    )
