from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import and_, or_, func, desc
from decimal import Decimal

from app.marketplace import models, schemas
from app.auth.models import User
from app.documents.models import Document
import logging

logger = logging.getLogger(__name__)

class LawyerService:
    @staticmethod
    def create_lawyer_profile(db: Session, lawyer_data: schemas.LawyerCreate, user_id: int) -> models.Lawyer:
        """Criar perfil de advogado"""
        
        # Verificar se já existe perfil para este usuário
        existing = db.query(models.Lawyer).filter(models.Lawyer.user_id == user_id).first()
        if existing:
            raise ValueError("User already has a lawyer profile")
        
        # Verificar se OAB já existe
        existing_oab = db.query(models.Lawyer).filter(
            and_(
                models.Lawyer.oab_number == lawyer_data.oab_number,
                models.Lawyer.oab_state == lawyer_data.oab_state
            )
        ).first()
        if existing_oab:
            raise ValueError("OAB number already registered")
        
        # Criar perfil
        db_lawyer = models.Lawyer(
            user_id=user_id,
            oab_number=lawyer_data.oab_number,
            oab_state=lawyer_data.oab_state,
            bio=lawyer_data.bio,
            experience_years=lawyer_data.experience_years,
            hourly_rate=lawyer_data.hourly_rate,
            consultation_rate=lawyer_data.consultation_rate,
            is_available=lawyer_data.is_available
        )
        
        # Adicionar especialidades
        if lawyer_data.specialty_ids:
            specialties = db.query(models.LawyerSpecialty).filter(
                models.LawyerSpecialty.id.in_(lawyer_data.specialty_ids)
            ).all()
            db_lawyer.specialties.extend(specialties)
        
        db.add(db_lawyer)
        db.commit()
        db.refresh(db_lawyer)
        
        return db_lawyer
    
    @staticmethod
    def search_lawyers(
        db: Session,
        specialty_ids: Optional[List[int]] = None,
        location: Optional[str] = None,
        min_rating: Optional[float] = None,
        max_hourly_rate: Optional[Decimal] = None,
        available_only: bool = True,
        skip: int = 0,
        limit: int = 20
    ) -> Dict[str, Any]:
        """Buscar advogados com filtros"""
        
        query = db.query(models.Lawyer).options(
            joinedload(models.Lawyer.user),
            joinedload(models.Lawyer.specialties)
        )
        
        # Filtros
        if available_only:
            query = query.filter(models.Lawyer.is_available == True)
        
        if specialty_ids:
            query = query.join(models.Lawyer.specialties).filter(
                models.LawyerSpecialty.id.in_(specialty_ids)
            )
        
        if min_rating:
            query = query.filter(
                or_(
                    models.Lawyer.rating == None,
                    models.Lawyer.rating >= min_rating
                )
            )
        
        if max_hourly_rate:
            query = query.filter(
                or_(
                    models.Lawyer.hourly_rate == None,
                    models.Lawyer.hourly_rate <= max_hourly_rate
                )
            )
        
        if location:
            query = query.join(models.Lawyer.user).filter(
                func.lower(User.location).contains(location.lower())
            )
        
        # Contar total
        total = query.count()
        
        # Aplicar paginação e ordenação
        lawyers = query.order_by(
            desc(models.Lawyer.rating),
            desc(models.Lawyer.total_reviews),
            models.Lawyer.created_at
        ).offset(skip).limit(limit).all()
        
        return {
            "lawyers": lawyers,
            "total": total,
            "page": skip // limit + 1,
            "per_page": limit,
            "total_pages": (total + limit - 1) // limit
        }
    
    @staticmethod
    def update_lawyer_rating(db: Session, lawyer_id: int):
        """Atualizar rating do advogado baseado nas avaliações"""
        
        # Calcular nova média
        result = db.query(
            func.avg(models.Review.rating).label('avg_rating'),
            func.count(models.Review.id).label('total_reviews')
        ).filter(models.Review.lawyer_id == lawyer_id).first()
        
        if result and getattr(result, 'total_reviews', 0) > 0:
            lawyer = db.query(models.Lawyer).filter(models.Lawyer.id == lawyer_id).first()
            if lawyer:
                lawyer.rating = float(result.avg_rating)
                lawyer.total_reviews = result.total_reviews
                db.commit()

class ConsultationService:
    @staticmethod
    def create_consultation(
        db: Session, 
        consultation_data: schemas.ConsultationCreate, 
        client_id: int
    ) -> models.Consultation:
        """Criar nova consulta"""
        
        # Verificar se advogado existe e está disponível
        lawyer = db.query(models.Lawyer).filter(
            and_(
                models.Lawyer.id == consultation_data.lawyer_id,
                models.Lawyer.is_available == True
            )
        ).first()
        
        if not lawyer:
            raise ValueError("Lawyer not found or not available")
        
        # Verificar documento se especificado
        if consultation_data.document_id:
            document = db.query(Document).filter(
                and_(
                    Document.id == consultation_data.document_id,
                    Document.owner_id == client_id
                )
            ).first()
            if not document:
                raise ValueError("Document not found or not owned by client")
        
        # Criar consulta
        db_consultation = models.Consultation(
            client_id=client_id,
            lawyer_id=consultation_data.lawyer_id,
            document_id=consultation_data.document_id,
            title=consultation_data.title,
            description=consultation_data.description,
            consultation_type=consultation_data.consultation_type,
            priority=consultation_data.priority,
            deadline=consultation_data.deadline,
            status=schemas.ConsultationStatus.PENDING
        )
        
        db.add(db_consultation)
        db.commit()
        db.refresh(db_consultation)
        
        return db_consultation
    
    @staticmethod
    def respond_to_consultation(
        db: Session,
        consultation_id: int,
        lawyer_id: int,
        response_data: schemas.ConsultationResponse
    ) -> models.Consultation:
        """Advogado responder à consulta"""
        
        consultation = db.query(models.Consultation).filter(
            and_(
                models.Consultation.id == consultation_id,
                models.Consultation.lawyer_id == lawyer_id,
                models.Consultation.status == schemas.ConsultationStatus.PENDING
            )
        ).first()
        
        if not consultation:
            raise ValueError("Consultation not found or not pending")
        
        # Atualizar consulta
        consultation.status = schemas.ConsultationStatus.ACCEPTED
        consultation.estimated_hours = response_data.estimated_hours
        consultation.hourly_rate = response_data.hourly_rate
        consultation.total_cost = response_data.total_cost
        
        db.commit()
        db.refresh(consultation)
        
        return consultation
    
    @staticmethod
    def complete_consultation(db: Session, consultation_id: int, lawyer_id: int) -> models.Consultation:
        """Marcar consulta como concluída"""
        
        consultation = db.query(models.Consultation).filter(
            and_(
                models.Consultation.id == consultation_id,
                models.Consultation.lawyer_id == lawyer_id,
                models.Consultation.status == schemas.ConsultationStatus.IN_PROGRESS
            )
        ).first()
        
        if not consultation:
            raise ValueError("Consultation not found or not in progress")
        
        consultation.status = schemas.ConsultationStatus.COMPLETED
        consultation.completed_at = func.now()
        
        db.commit()
        db.refresh(consultation)
        
        return consultation

class ReviewService:
    @staticmethod
    def create_review(
        db: Session,
        consultation_id: int,
        reviewer_id: int,
        review_data: schemas.ReviewCreate
    ) -> models.Review:
        """Criar avaliação"""
        
        # Verificar se consulta existe e foi concluída
        consultation = db.query(models.Consultation).filter(
            and_(
                models.Consultation.id == consultation_id,
                models.Consultation.client_id == reviewer_id,
                models.Consultation.status == schemas.ConsultationStatus.COMPLETED
            )
        ).first()
        
        if not consultation:
            raise ValueError("Consultation not found or not completed")
        
        # Verificar se já existe avaliação
        existing_review = db.query(models.Review).filter(
            models.Review.consultation_id == consultation_id
        ).first()
        
        if existing_review:
            raise ValueError("Review already exists for this consultation")
        
        # Criar avaliação
        db_review = models.Review(
            consultation_id=consultation_id,
            reviewer_id=reviewer_id,
            lawyer_id=consultation.lawyer_id,
            rating=review_data.rating,
            comment=review_data.comment,
            is_public=review_data.is_public
        )
        
        db.add(db_review)
        db.commit()
        db.refresh(db_review)
        
        # Atualizar rating do advogado
        LawyerService.update_lawyer_rating(db, consultation.lawyer_id)
        
        return db_review
