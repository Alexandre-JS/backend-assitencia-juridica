import os
import tempfile
import logging
from typing import Optional, Dict, Any, List
import asyncio
import aiofiles
from pathlib import Path
from io import BytesIO

# OCR Libraries
import pytesseract
from PIL import Image
import pdf2image
import cv2
import numpy as np

# Cloud OCR (opcional)
try:
    from google.cloud import vision
    GOOGLE_VISION_AVAILABLE = True
except ImportError:
    GOOGLE_VISION_AVAILABLE = False

logger = logging.getLogger(__name__)

class OCRService:
    def __init__(self):
        self.tesseract_config = '--oem 3 --psm 6 -l por'  # Português
        self.supported_formats = {'.pdf', '.png', '.jpg', '.jpeg', '.tiff', '.bmp'}
    
    async def extract_text_from_file(self, file_path: str, mime_type: str) -> Dict[str, Any]:
        """Extrair texto de arquivo usando OCR"""
        
        try:
            if mime_type == "application/pdf":
                return await self._extract_from_pdf(file_path)
            elif mime_type.startswith("image/"):
                return await self._extract_from_image(file_path)
            elif mime_type == "text/plain":
                return await self._extract_from_text(file_path)
            elif mime_type in ["application/msword", 
                              "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]:
                return await self._extract_from_word(file_path)
            else:
                return {"text": "", "confidence": 0.0, "error": "Unsupported format"}
                
        except Exception as e:
            logger.error(f"OCR error for {file_path}: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    async def _extract_from_pdf(self, file_path: str) -> Dict[str, Any]:
        """Extrair texto de PDF"""
        
        try:
            # Primeiro tentar extrair texto nativo
            import PyPDF2
            async with aiofiles.open(file_path, 'rb') as file:
                content = await file.read()
            
            # Tentar texto nativo primeiro
            try:
                pdf_reader = PyPDF2.PdfReader(BytesIO(content))
                native_text = ""
                for page in pdf_reader.pages:
                    native_text += (page.extract_text() or "") + "\n"
                
                if len(native_text.strip()) > 50:  # Se tem texto suficiente
                    return {
                        "text": native_text.strip(),
                        "confidence": 0.95,
                        "method": "native_pdf",
                        "pages": len(pdf_reader.pages)
                    }
            except Exception:
                pass
            
            # Se não conseguiu texto nativo, usar OCR
            return await self._pdf_ocr_extraction(file_path)
            
        except Exception as e:
            logger.error(f"PDF extraction error: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    async def _pdf_ocr_extraction(self, file_path: str) -> Dict[str, Any]:
        """OCR em PDF convertendo para imagens"""
        
        try:
            # Converter PDF para imagens
            pages = pdf2image.convert_from_path(file_path, dpi=300)
            
            all_text = ""
            total_confidence = 0.0
            
            for i, page in enumerate(pages):
                # Pré-processamento da imagem
                page_array = np.array(page)
                processed_image = self._preprocess_image(page_array)
                
                # OCR na página
                if GOOGLE_VISION_AVAILABLE and os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
                    page_result = await self._google_vision_ocr(processed_image)
                else:
                    page_result = await self._tesseract_ocr(processed_image)
                
                all_text += f"\n--- Página {i+1} ---\n"
                all_text += page_result.get("text", "")
                total_confidence += page_result.get("confidence", 0.0)
            
            avg_confidence = total_confidence / len(pages) if pages else 0.0
            
            return {
                "text": all_text.strip(),
                "confidence": avg_confidence,
                "method": "ocr_pdf",
                "pages": len(pages)
            }
            
        except Exception as e:
            logger.error(f"PDF OCR error: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    async def _extract_from_image(self, file_path: str) -> Dict[str, Any]:
        """Extrair texto de imagem"""
        
        try:
            # Carregar e pré-processar imagem
            image = cv2.imread(file_path)
            if image is None:
                return {"text": "", "confidence": 0.0, "error": "Could not load image"}
            
            processed_image = self._preprocess_image(image)
            
            # OCR
            if GOOGLE_VISION_AVAILABLE and os.getenv('GOOGLE_APPLICATION_CREDENTIALS'):
                result = await self._google_vision_ocr(processed_image)
            else:
                result = await self._tesseract_ocr(processed_image)
            
            return result
            
        except Exception as e:
            logger.error(f"Image OCR error: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    def _preprocess_image(self, image: np.ndarray) -> np.ndarray:
        """Pré-processar imagem para melhor OCR"""
        
        # Converter para grayscale
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        else:
            gray = image
        
        # Redução de ruído
        denoised = cv2.medianBlur(gray, 3)
        
        # Binarização adaptativa
        binary = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Erosão e dilatação para limpar texto
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 1))
        processed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        
        return processed
    
    async def _tesseract_ocr(self, image: np.ndarray) -> Dict[str, Any]:
        """OCR usando Tesseract"""
        
        try:
            # Extrair texto
            text = pytesseract.image_to_string(image, config=self.tesseract_config)
            
            # Obter dados de confiança
            data = pytesseract.image_to_data(image, config=self.tesseract_config, output_type=pytesseract.Output.DICT)
            
            # Calcular confiança média
            confidences = []
            for conf in data.get('conf', []):
                try:
                    iv = int(conf)
                    if iv > 0:
                        confidences.append(iv)
                except Exception:
                    continue
            avg_confidence = (sum(confidences) / len(confidences)) / 100.0 if confidences else 0.0
            
            return {
                "text": (text or "").strip(),
                "confidence": avg_confidence,
                "method": "tesseract",
                "word_count": len((text or "").split())
            }
            
        except Exception as e:
            logger.error(f"Tesseract OCR error: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    async def _google_vision_ocr(self, image: np.ndarray) -> Dict[str, Any]:
        """OCR usando Google Vision API"""
        
        if not GOOGLE_VISION_AVAILABLE:
            return await self._tesseract_ocr(image)
        
        try:
            client = vision.ImageAnnotatorClient()
            
            # Converter imagem para bytes
            _, buffer = cv2.imencode('.png', image)
            image_bytes = buffer.tobytes()
            
            # Criar objeto de imagem
            vision_image = vision.Image(content=image_bytes)
            
            # Fazer OCR
            response = client.text_detection(image=vision_image)
            texts = response.text_annotations
            
            if texts:
                full_text = texts[0].description
                # Google Vision não fornece confiança por padrão
                confidence = 0.9  # Assumir alta confiança
                
                return {
                    "text": full_text.strip(),
                    "confidence": confidence,
                    "method": "google_vision",
                    "word_count": len(full_text.split())
                }
            else:
                return {"text": "", "confidence": 0.0, "method": "google_vision"}
                
        except Exception as e:
            logger.error(f"Google Vision OCR error: {e}")
            # Fallback para Tesseract
            return await self._tesseract_ocr(image)
    
    async def _extract_from_text(self, file_path: str) -> Dict[str, Any]:
        """Extrair texto de arquivo texto simples"""
        
        try:
            async with aiofiles.open(file_path, 'r', encoding='utf-8') as file:
                text = await file.read()
            
            return {
                "text": text,
                "confidence": 1.0,
                "method": "direct_text",
                "word_count": len(text.split())
            }
            
        except UnicodeDecodeError:
            # Tentar outros encodings
            for encoding in ['latin-1', 'cp1252', 'iso-8859-1']:
                try:
                    async with aiofiles.open(file_path, 'r', encoding=encoding) as file:
                        text = await file.read()
                    
                    return {
                        "text": text,
                        "confidence": 0.9,
                        "method": f"direct_text_{encoding}",
                        "word_count": len(text.split())
                    }
                except:
                    continue
            
            return {"text": "", "confidence": 0.0, "error": "Encoding error"}
        
        except Exception as e:
            logger.error(f"Text extraction error: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
    
    async def _extract_from_word(self, file_path: str) -> Dict[str, Any]:
        """Extrair texto de documentos Word"""
        
        try:
            import python_docx2txt
            text = python_docx2txt.process(file_path)
            
            if text:
                return {
                    "text": text.strip(),
                    "confidence": 0.95,
                    "method": "docx_extraction",
                    "word_count": len(text.split())
                }
            else:
                return {"text": "", "confidence": 0.0, "error": "No text found in document"}
                
        except ImportError:
            logger.warning("python-docx2txt not available, using alternative method")
            # Fallback usando python-docx
            try:
                from docx import Document
                doc = Document(file_path)
                text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
                
                return {
                    "text": text.strip(),
                    "confidence": 0.95,
                    "method": "docx_native",
                    "word_count": len(text.split())
                }
            except Exception as e:
                logger.error(f"Word fallback error: {e}")
                return {"text": "", "confidence": 0.0, "error": "Could not process Word document"}
        
        except Exception as e:
            logger.error(f"Word extraction error: {e}")
            return {"text": "", "confidence": 0.0, "error": str(e)}
