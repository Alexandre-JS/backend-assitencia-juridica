from sqlalchemy import Boolean, Column, Integer, String, DateTime, Text, ForeignKey, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum
from app.database import Base

class AnalysisStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    
    # Relacionamentos
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    document = relationship("Document", back_populates="analyses")
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User")
    
    # Status e metadados
    status = Column(String, default=AnalysisStatus.PENDING.value)
    progress_percentage = Column(Float, default=0.0)
    
    # Resultados da análise
    risk_score = Column(Float, nullable=True)  # 0-100
    risk_level = Column(String, nullable=True)  # low, medium, high, critical
    
    # Análise de conteúdo
    summary = Column(Text, nullable=True)
    key_clauses = Column(JSON, nullable=True)  # Lista de cláusulas importantes
    potential_issues = Column(JSON, nullable=True)  # Lista de problemas identificados
    recommendations = Column(JSON, nullable=True)  # Lista de recomendações
    
    # Metadados técnicos
    ai_model_used = Column(String, nullable=True)
    processing_time_seconds = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)  # 0-1
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

class LegalRule(Base):
    __tablename__ = "legal_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    category = Column(String, nullable=False)  # contract, labor, tax, etc.
    rule_name = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String, nullable=False)  # low, medium, high, critical
    keywords = Column(JSON, nullable=True)  # Palavras-chave para detecção
    regex_patterns = Column(JSON, nullable=True)  # Padrões regex
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
