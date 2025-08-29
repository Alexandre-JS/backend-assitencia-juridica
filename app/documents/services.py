from app.core.ocr_service import OCRService
from app.core.document_processor import DocumentProcessor
from app.database import mongodb
import hashlib
from datetime import datetime

class DocumentService:
    def __init__(self):
        self.upload_dir = "uploads"
        os.makedirs(self.upload_dir, exist_ok=True)
        self.ocr_service = OCRService()
        self.document_processor = DocumentProcessor()
    
    # ... (métodos anteriores permanecem iguais)
    
    async def process_document_content(self, document_id: int, file_path: str, mime_type: str) -> Dict[str, Any]:
        """Processar conteúdo do documento com OCR e análise estrutural"""
        
        try:
            # 1. Extração de texto via OCR
            ocr_result = await self.ocr_service.extract_text_from_file(file_path, mime_type)
            
            if not ocr_result.get("text"):
                logger.warning(f"No text extracted from document {document_id}")
                return {"error": "No text could be extracted"}
            
            extracted_text = ocr_result["text"]
            
            # 2. Análise estrutural do documento
            document_type = "contract"  # Inferir tipo baseado no conteúdo
            if "parecer" in extracted_text.lower() or "consulta" in extracted_text.lower():
                document_type = "legal_opinion"
            
            structure_analysis = self.document_processor.analyze_document_structure(
                extracted_text, document_type
            )
            
            # 3. Identificação de fatores de risco
            risk_analysis = self.document_processor.identify_risk_factors(extracted_text)
            
            # 4. Extração de cláusulas-chave
            key_clauses = self.document_processor.extract_key_clauses(extracted_text)
            
            # 5. Salvar resultados processados no MongoDB
            processed_data = {
                "document_id": document_id,
                "original_content": extracted_text,
                "ocr_metadata": {
                    "confidence": ocr_result.get("confidence", 0.0),
                    "method": ocr_result.get("method", "unknown"),
                    "word_count": ocr_result.get("word_count", 0)
                },
                "structure_analysis": structure_analysis,
                "risk_analysis": risk_analysis,
                "key_clauses": key_clauses,
                "processing_timestamp": datetime.utcnow().isoformat(),
                "content_hash": hashlib.md5(extracted_text.encode()).hexdigest()
            }
            
            # Salvar no MongoDB
            mongodb.processed_documents.insert_one(processed_data)
            
            logger.info(f"Document {document_id} processed successfully")
            
            return {
                "success": True,
                "text_length": len(extracted_text),
                "ocr_confidence": ocr_result.get("confidence", 0.0),
                "structure_score": structure_analysis.get("structure_score", 0.0),
                "risk_score": risk_analysis.get("overall_risk_score", 0),
                "key_clauses_count": len(key_clauses)
            }
            
        except Exception as e:
            logger.error(f"Error processing document {document_id}: {e}")
            return {"error": str(e)}
    
    def get_processed_document(self, document_id: int) -> Optional[Dict[str, Any]]:
        """Obter documento processado do MongoDB"""
        
        try:
            processed_doc = mongodb.processed_documents.find_one(
                {"document_id": document_id}
            )
            return processed_doc
        except Exception as e:
            logger.error(f"Error retrieving processed document {document_id}: {e}")
            return None