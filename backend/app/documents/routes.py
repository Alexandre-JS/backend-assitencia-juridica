from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status
from sqlalchemy.orm import Session
from typing import List, Optional
import os

from app.database import get_db
from app.core.deps import get_current_active_user
from app.documents import models, schemas, services
from app.auth.models import User

router = APIRouter()
document_service = services.DocumentService()

@router.post("/upload", response_model=schemas.DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    document_type: schemas.DocumentType = schemas.DocumentType.OTHER,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Upload de documento"""
    
    # Validar arquivo
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No file provided"
        )
    
    # Validar tamanho (10MB max)
    MAX_SIZE = 10 * 1024 * 1024  # 10MB
    content = await file.read()
    if len(content) > MAX_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File too large. Maximum size is 10MB"
        )
    
    # Reset file pointer
    await file.seek(0)
    
    # Validar tipo MIME
    allowed_types = [
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain"
    ]
    
    mime_type = document_service.get_mime_type(file.filename)
    if mime_type not in allowed_types:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type {mime_type} not supported"
        )
    
    try:
        # Salvar arquivo
        file_path, unique_filename = await document_service.save_uploaded_file(file)
        
        # Extrair preview do texto
        content_preview = await document_service.extract_text_preview(file_path, mime_type)
        
        # Criar registro no banco
        db_document = models.Document(
            filename=unique_filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=len(content),
            mime_type=mime_type,
            owner_id=current_user.id,
            document_type=document_type,
            status=schemas.DocumentStatus.UPLOADED,
            content_preview=content_preview,
            has_ocr=False
        )
        
        db.add(db_document)
        db.commit()
        db.refresh(db_document)
        
        # Armazenar conteúdo no MongoDB (assíncrono)
        await document_service.store_document_content(
            db_document.id, file_path, mime_type
        )
        
        return schemas.DocumentUploadResponse(
            document=schemas.Document.from_orm(db_document),
            message="Document uploaded successfully"
        )
        
    except Exception as e:
        # Cleanup arquivo se erro
        if 'file_path' in locals():
            try:
                os.remove(file_path)
            except:
                pass
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading document: {str(e)}"
        )

@router.get("/", response_model=schemas.DocumentList)
def list_documents(
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    document_type: Optional[schemas.DocumentType] = None,
    status: Optional[schemas.DocumentStatus] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Listar documentos do usuário"""
    
    query = db.query(models.Document).filter(models.Document.owner_id == current_user.id)
    
    # Filtros opcionais
    if document_type:
        query = query.filter(models.Document.document_type == document_type)
    
    if status:
        query = query.filter(models.Document.status == status)
    
    # Contar total
    total = query.count()
    
    # Aplicar paginação
    documents = query.order_by(models.Document.created_at.desc()).offset(skip).limit(limit).all()
    
    return schemas.DocumentList(
        documents=[schemas.Document.from_orm(doc) for doc in documents],
        total=total,
        page=skip // limit + 1,
        per_page=limit
    )

@router.get("/{document_id}", response_model=schemas.Document)
def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Obter documento específico"""
    
    document = db.query(models.Document).filter(
        models.Document.id == document_id,
        models.Document.owner_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return schemas.Document.from_orm(document)

@router.put("/{document_id}", response_model=schemas.Document)
def update_document(
    document_id: int,
    document_update: schemas.DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Atualizar documento"""
    
    document = db.query(models.Document).filter(
        models.Document.id == document_id,
        models.Document.owner_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Atualizar campos
    update_data = document_update.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(document, field, value)
    
    db.commit()
    db.refresh(document)
    
    return schemas.Document.from_orm(document)

@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Deletar documento"""
    
    document = db.query(models.Document).filter(
        models.Document.id == document_id,
        models.Document.owner_id == current_user.id
    ).first()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    # Remover arquivo do sistema
    try:
        os.remove(document.file_path)
    except:
        pass
    
    # Remover do MongoDB
    try:
        from app.database import mongodb
        mongodb.document_contents.delete_one({"document_id": document_id})
    except:
        pass
    
    # Remover do banco
    db.delete(document)
    db.commit()
    
    return {"message": "Document deleted successfully"}
