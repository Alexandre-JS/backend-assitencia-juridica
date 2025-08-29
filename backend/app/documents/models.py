from sqlalchemy import Boolean, Column, Integer, String, DateTime, Text, ForeignKey, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from enum import Enum
from app.database import Base

class DocumentType(str, Enum):
    CONTRACT = "contract"
    AGREEMENT = "agreement"
    LEGAL_OPINION = "legal_opinion"
    COURT_FILING = "court_filing"
    REGULATION = "regulation"
    OTHER = "other"

class DocumentStatus(str, Enum):
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    ANALYZED = "analyzed"
    ERROR = "error"

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    filename = Column(String, nullable=False)
    original_filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_size = Column(Integer, nullable=False)
    mime_type = Column(String, nullable=False)
    
    # Relacionamento com usuário
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    owner = relationship("User")
    
    # Metadados do documento
    document_type = Column(SQLEnum(DocumentType), default=DocumentType.OTHER)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.UPLOADED)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # OCR e conteúdo
    has_ocr = Column(Boolean, default=False)
    content_preview = Column(Text, nullable=True)  # Primeiros 500 chars
    
    # Relacionamento com análises
    analyses = relationship("Analysis", back_populates="document")
