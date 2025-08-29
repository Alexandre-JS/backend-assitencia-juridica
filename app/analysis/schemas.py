from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Union
from datetime import datetime
from enum import Enum

class AnalysisStatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class RiskLevelEnum(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class KeyClause(BaseModel):
    clause_text: str
    importance: str  # high, medium, low
    line_number: Optional[int] = None
    category: str  # payment, termination, liability, etc.

class PotentialIssue(BaseModel):
    issue_type: str
    description: str
    # aceitar tanto enum quanto string para compatibilidade com regras DB
    severity: Union[RiskLevelEnum, str]
    location: Optional[str] = None
    suggested_action: str

class Recommendation(BaseModel):
    title: str
    description: str
    priority: str  # high, medium, low
    category: str

class AnalysisBase(BaseModel):
    document_id: int

class AnalysisCreate(AnalysisBase):
    pass

class AnalysisResult(BaseModel):
    id: int
    document_id: int
    status: AnalysisStatusEnum
    progress_percentage: float
    risk_score: Optional[float] = None
    risk_level: Optional[RiskLevelEnum] = None
    summary: Optional[str] = None
    key_clauses: Optional[List[KeyClause]] = None
    potential_issues: Optional[List[PotentialIssue]] = None
    recommendations: Optional[List[Recommendation]] = None
    ai_model_used: Optional[str] = None
    processing_time_seconds: Optional[float] = None
    confidence_score: Optional[float] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        # Pydantic v1 requires orm_mode=True; v2 uses from_attributes=True.
        orm_mode = True
        try:
            # set from_attributes if using Pydantic v2 (harmless if attribute not used)
            from_attributes = True
        except Exception:
            pass

# Pydantic usado para retornar status de uma análise (evita colisão com enums)
class AnalysisStatusOut(BaseModel):
    id: int
    status: AnalysisStatusEnum
    progress_percentage: float
    message: Optional[str] = None

    class Config:
        orm_mode = True
        try:
            from_attributes = True
        except Exception:
            pass

class AnalysisList(BaseModel):
    analyses: List[AnalysisResult]
    total: int
    page: int
    per_page: int

    class Config:
        orm_mode = True
        try:
            from_attributes = True
        except Exception:
            pass