import os
import uuid
import aiofiles
from fastapi import UploadFile, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
import mimetypes
from pathlib import Path

from app.documents import models, schemas
from app.config import settings
from app.database import mongodb
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

class DocumentService:
    def __init__(self):
        self.upload_dir = "uploads"
        os.makedirs(self.upload_dir, exist_ok=True)
    
    async def save_uploaded_file(self, file: UploadFile) -> tuple[str, str]:
        """Salva arquivo no sistema e retorna (file_path, filename)"""
        # Gerar nome único
        file_extension = Path(file.filename).suffix
        unique_filename = f"{uuid.uuid4()}{file_extension}"
        file_path = os.path.join(self.upload_dir, unique_filename)
        
        # Salvar arquivo
        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()
            await out_file.write(content)
        
        return file_path, unique_filename
    
    def get_mime_type(self, filename: str) -> str:
        """Detecta tipo MIME do arquivo"""
        mime_type, _ = mimetypes.guess_type(filename)
        return mime_type or "application/octet-stream"
    
    async def extract_text_preview(self, file_path: str, mime_type: str) -> Optional[str]:
        """Extrai preview do texto do documento"""
        try:
            if mime_type == "text/plain":
                async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
                    content = await file.read(500)
                    return content
            elif mime_type == "application/pdf":
                # TODO: Implementar extração PDF
                return "PDF document - preview not available yet"
            else:
                return None
        except Exception as e:
            logger.error(f"Error extracting text preview: {e}")
            return None
    
    async def store_document_content(self, document_id: int, file_path: str, mime_type: str):
        """Armazena conteúdo completo no MongoDB"""
        try:
            # Ler conteúdo do arquivo
            async with aiofiles.open(file_path, 'rb') as file:
                content = await file.read()
            
            # Salvar no MongoDB
            document_data = {
                "document_id": document_id,
                "content": content,
                "mime_type": mime_type,
                "created_at": datetime.utcnow()
            }
            
            mongodb.document_contents.insert_one(document_data)
            logger.info(f"Document content stored in MongoDB for document {document_id}")
            
        except Exception as e:
            logger.error(f"Error storing document content: {e}")
            raise
