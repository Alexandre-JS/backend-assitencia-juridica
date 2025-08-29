from pydantic import BaseModel, Field, validator
from typing import Optional, List
from datetime import datetime
from decimal import Decimal
from enum import Enum

class ConsultationType(str, Enum):
    DOCUMENT_REVIEW = "document_review"
    LEGAL_ADVICE = "legal_advice"
    CONTRACT_DRAFT = "contract_draft"
    LITIGATION_SUPPORT = "litigation_support"
    OTHER = "other"

class ConsultationStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class ConsultationPriority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

# Schemas para Especialidades
class LawyerSpecialtyBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = None

class LawyerSpecialtyCreate(LawyerSpecialtyBase):
    pass

class LawyerSpecialty(LawyerSpecialtyBase):
    id: int
    is_active: bool = True

    class Config:
        from_attributes = True

# Schemas para Advogados
class LawyerBase(BaseModel):
    oab_number: str = Field(..., max_length=50)
    oab_state: str = Field(..., max_length=2)
    bio: Optional[str] = None
    experience_years: Optional[int] = Field(None, ge=0, le=60)
    hourly_rate: Optional[Decimal] = Field(None, ge=0)
    consultation_rate: Optional[Decimal] = Field(None, ge=0)
    is_available: bool = True

    @validator('oab_state')
    def validate_oab_state(cls, v):
        valid_states = ['AC', 'AL', 'AP', 'AM', 'BA', 'CE', 'DF', 'ES', 'GO', 
                       'MA', 'MT', 'MS', 'MG', 'PA', 'PB', 'PR', 'PE', 'PI', 
                       'RJ', 'RN', 'RS', 'RO', 'RR', 'SC', 'SP', 'SE', 'TO']
        if v.upper() not in valid_states:
            raise ValueError('Invalid OAB state')
        return v.upper()

class LawyerCreate(LawyerBase):
    specialty_ids: List[int] = []

class LawyerUpdate(BaseModel):
    bio: Optional[str] = None
    experience_years: Optional[int] = Field(None, ge=0, le=60)
    hourly_rate: Optional[Decimal] = Field(None, ge=0)
    consultation_rate: Optional[Decimal] = Field(None, ge=0)
    is_available: Optional[bool] = None
    specialty_ids: Optional[List[int]] = None

class LawyerProfile(LawyerBase):
    id: int
    user_id: int
    is_verified: bool
    rating: Optional[float] = None
    total_reviews: int
    profile_photo_url: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Dados do usuário
    full_name: str
    email: str
    location: Optional[str] = None
    
    # Especialidades
    specialties: List[LawyerSpecialty] = []

    class Config:
        from_attributes = True

class LawyerSearchResult(BaseModel):
    lawyers: List[LawyerProfile]
    total: int
    page: int
    per_page: int
    total_pages: int

# Schemas para Consultas
class ConsultationBase(BaseModel):
    title: str = Field(..., max_length=200)
    description: str = Field(..., min_length=10)
    consultation_type: ConsultationType
    priority: ConsultationPriority = ConsultationPriority.MEDIUM
    deadline: Optional[datetime] = None

class ConsultationCreate(ConsultationBase):
    lawyer_id: int
    document_id: Optional[int] = None

class ConsultationUpdate(BaseModel):
    title: Optional[str] = Field(None, max_length=200)
    description: Optional[str] = Field(None, min_length=10)
    priority: Optional[ConsultationPriority] = None
    deadline: Optional[datetime] = None

class ConsultationResponse(BaseModel):
    estimated_hours: Optional[float] = Field(None, ge=0)
    hourly_rate: Optional[Decimal] = Field(None, ge=0)
    total_cost: Optional[Decimal] = Field(None, ge=0)
    response_message: str

class Consultation(ConsultationBase):
    id: int
    client_id: int
    lawyer_id: int
    document_id: Optional[int] = None
    status: ConsultationStatus
    estimated_hours: Optional[float] = None
    hourly_rate: Optional[Decimal] = None
    total_cost: Optional[Decimal] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Informações relacionadas
    client_name: str
    lawyer_name: str
    document_title: Optional[str] = None

    class Config:
        from_attributes = True

class ConsultationList(BaseModel):
    consultations: List[Consultation]
    total: int
    page: int
    per_page: int

# Schemas para Avaliações
class ReviewBase(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: Optional[str] = None
    is_public: bool = True

class ReviewCreate(ReviewBase):
    pass

class Review(ReviewBase):
    id: int
    consultation_id: int
    reviewer_id: int
    lawyer_id: int
    created_at: datetime
    
    # Informações do revisor
    reviewer_name: str

    class Config:
        from_attributes = True

class LawyerReviews(BaseModel):
    lawyer_id: int
    reviews: List[Review]
    average_rating: float
    total_reviews: int
