from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum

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

class DocumentBase(BaseModel):
    filename: str
    document_type: DocumentType = DocumentType.OTHER

class DocumentCreate(DocumentBase):
    pass

class DocumentUpdate(BaseModel):
    filename: Optional[str] = None
    document_type: Optional[DocumentType] = None

class DocumentInDB(DocumentBase):
    id: int
    original_filename: str
    file_path: str
    file_size: int
    mime_type: str
    owner_id: int
    status: DocumentStatus
    has_ocr: bool
    content_preview: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]

    class Config:
        from_attributes = True

class Document(DocumentInDB):
    pass

class DocumentList(BaseModel):
    documents: List[Document]
    total: int
    page: int
    per_page: int

class DocumentUploadResponse(BaseModel):
    document: Document
    message: str = "Document uploaded successfully"
