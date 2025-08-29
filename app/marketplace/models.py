from sqlalchemy import Boolean, Column, Integer, String, DateTime, Text, ForeignKey, Float, Numeric, Table
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from sqlalchemy import Enum as SQLEnum
import sqlalchemy as sa  # <-- ADDED: required for sa.UniqueConstraint / sa.CheckConstraint
from enum import Enum
from app.database import Base

class Lawyer(Base):
    __tablename__ = "lawyers"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True)
    
    # Informações profissionais
    oab_number = Column(String(50), nullable=False)
    oab_state = Column(String(2), nullable=False)  # SP, RJ, MG, etc.
    is_verified = Column(Boolean, default=False)
    
    # Perfil profissional
    bio = Column(Text, nullable=True)
    experience_years = Column(Integer, nullable=True)
    hourly_rate = Column(Numeric(10, 2), nullable=True)
    consultation_rate = Column(Numeric(10, 2), nullable=True)
    
    # Status e avaliações
    is_available = Column(Boolean, default=True)
    rating = Column(Float, nullable=True)
    total_reviews = Column(Integer, default=0)
    
    # Mídia
    profile_photo_url = Column(String, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relacionamentos
    user = relationship("User")
    specialties = relationship("LawyerSpecialty", secondary=lawyer_specialty_association, back_populates="lawyers")
    consultations = relationship("Consultation", back_populates="lawyer")
    reviews = relationship("Review", back_populates="lawyer")
    
    # Constraint única para OAB
    __table_args__ = (
        sa.UniqueConstraint('oab_number', 'oab_state', name='unique_oab_per_state'),
    )

class Review(Base):
    __tablename__ = "reviews"
    
    id = Column(Integer, primary_key=True, index=True)
    consultation_id = Column(Integer, ForeignKey("consultations.id"), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    lawyer_id = Column(Integer, ForeignKey("lawyers.id"), nullable=False)
    
    # Avaliação
    rating = Column(Integer, nullable=False)  # 1-5 stars
    comment = Column(Text, nullable=True)
    is_public = Column(Boolean, default=True)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relacionamentos
    consultation = relationship("Consultation", back_populates="review")
    reviewer = relationship("User")
    lawyer = relationship("Lawyer", back_populates="reviews")
    
    # Constraints
    __table_args__ = (
        sa.CheckConstraint('rating >= 1 AND rating <= 5', name='check_rating_range'),
    )