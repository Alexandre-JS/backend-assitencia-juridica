import asyncio
import time
from typing import Optional, Dict, Any, List
import openai
from sqlalchemy.orm import Session
import json
import re
import logging
from datetime import datetime

from app.analysis import models, schemas
from app.documents.models import Document
from app.database import mongodb, SessionLocal
from app.config import settings

logger = logging.getLogger(__name__)

class AIAnalysisService:
    def __init__(self):
        if getattr(settings, "OPENAI_API_KEY", None):
            openai.api_key = settings.OPENAI_API_KEY
        self.model = "gpt-4"
    
    async def analyze_document(self, analysis_id: int):
        """Análise principal do documento usando IA — abre sessão própria."""
        session: Optional[Session] = None
        try:
            session = SessionLocal()
            analysis = session.query(models.Analysis).filter(models.Analysis.id == analysis_id).first()
            if not analysis:
                logger.error(f"Analysis {analysis_id} not found")
                return
            
            try:
                # Atualizar status
                analysis.status = schemas.AnalysisStatusEnum.PROCESSING.value
                analysis.progress_percentage = 10.0
                session.commit()
                
                start_time = time.time()
                
                # 1. Extrair conteúdo do documento
                document_content = await self._get_document_content(analysis.document_id)
                analysis.progress_percentage = 30.0
                session.commit()
                
                if not document_content:
                    raise Exception("Could not extract document content")
                
                # 2. Análise com GPT-4
                analysis_result = await self._analyze_with_gpt4(document_content)
                analysis.progress_percentage = 70.0
                session.commit()
                
                # 3. Aplicar regras legais locais
                legal_issues = await self._apply_legal_rules(document_content, session)
                analysis.progress_percentage = 85.0
                session.commit()
                
                # 4. Combinar resultados
                final_result = await self._combine_results(analysis_result, legal_issues)
                analysis.progress_percentage = 95.0
                session.commit()
                
                # 5. Atualizar análise no banco
                processing_time = time.time() - start_time
                
                analysis.status = schemas.AnalysisStatusEnum.COMPLETED.value
                analysis.progress_percentage = 100.0
                analysis.risk_score = final_result.get('risk_score', 0)
                analysis.risk_level = final_result.get('risk_level', 'low')
                analysis.summary = final_result.get('summary', '')
                analysis.key_clauses = final_result.get('key_clauses', [])
                analysis.potential_issues = final_result.get('potential_issues', [])
                analysis.recommendations = final_result.get('recommendations', [])
                analysis.ai_model_used = self.model
                analysis.processing_time_seconds = processing_time
                analysis.confidence_score = final_result.get('confidence_score', 0.8)
                analysis.completed_at = datetime.utcnow()
                
                session.commit()
                
                logger.info(f"Analysis {analysis_id} completed successfully in {processing_time:.2f}s")
                
            except Exception as e:
                logger.exception(f"Error processing analysis {analysis_id}: {e}")
                # safe-fallback
                try:
                    analysis.status = schemas.AnalysisStatusEnum.FAILED.value
                    analysis.progress_percentage = 0.0
                    session.commit()
                except Exception:
                    session.rollback()
        except Exception as e:
            logger.exception(f"Unexpected error in analyze_document: {e}")
        finally:
            if session:
                session.close()
    
    async def _get_document_content(self, document_id: int) -> Optional[str]:
        """Extrair conteúdo do documento do MongoDB — retorna placeholder se ausente."""
        try:
            doc_content = mongodb.document_contents.find_one({"document_id": document_id})
            if doc_content:
                # ideal: extrair por mime_type; por enquanto, usar campo text ou content
                content = doc_content.get("text") or doc_content.get("content") or doc_content.get("raw") 
                if content:
                    return content
                # fallback: placeholder
                return f"Document content for document {document_id}"
            return None
        except Exception as e:
            logger.error(f"Error getting document content: {e}")
            return None
    
    async def _analyze_with_gpt4(self, content: str) -> Dict[str, Any]:
        """Análise usando GPT-4 (ou mock se OPENAI_API_KEY não estiver configurada)."""
        prompt = f"""
Analise o seguinte documento jurídico e forneça uma análise completa em formato JSON:

Documento:
{content}

Forneça a análise no formato JSON com campos: summary, risk_score, risk_level, confidence_score, key_clauses, potential_issues, recommendations.
"""
        try:
            if not getattr(settings, "OPENAI_API_KEY", None):
                # Mock response para desenvolvimento / testes locais
                return {
                    "summary": "Análise mock do documento - configure OPENAI_API_KEY para análise real",
                    "risk_score": 65,
                    "risk_level": "medium",
                    "confidence_score": 0.8,
                    "key_clauses": [
                        {
                            "clause_text": "Cláusula de exemplo identificada",
                            "importance": "high",
                            "category": "payment"
                        }
                    ],
                    "potential_issues": [
                        {
                            "issue_type": "Cláusula Vaga",
                            "description": "Algumas cláusulas precisam ser mais específicas",
                            "severity": "medium",
                            "suggested_action": "Revisar e especificar melhor os termos"
                        }
                    ],
                    "recommendations": [
                        {
                            "title": "Revisar Cláusulas de Pagamento",
                            "description": "As condições de pagamento devem ser mais claras",
                            "priority": "high",
                            "category": "legal"
                        }
                    ]
                }
            
            response = await openai.ChatCompletion.acreate(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Você é um especialista em análise de documentos jurídicos brasileiros."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            result_text = response.choices[0].message.content
            return json.loads(result_text)
        except Exception as e:
            logger.exception(f"Error with GPT-4 analysis: {e}")
            return {
                "summary": "Erro na análise com IA - análise básica aplicada",
                "risk_score": 50,
                "risk_level": "medium",
                "confidence_score": 0.5,
                "key_clauses": [],
                "potential_issues": [],
                "recommendations": []
            }
    
    async def _apply_legal_rules(self, content: str, db: Session) -> List[Dict[str, Any]]:
        """Aplicar regras legais locais armazenadas no Postgres."""
        issues = []
        try:
            rules = db.query(models.LegalRule).filter(models.LegalRule.is_active == True).all()
            for rule in rules:
                # Verificar keywords
                if rule.keywords:
                    for keyword in rule.keywords:
                        if keyword.lower() in content.lower():
                            issues.append({
                                "issue_type": rule.rule_name,
                                "description": rule.description,
                                "severity": rule.severity,
                                "suggested_action": f"Revisar conforme {rule.category}"
                            })
                            break
                
                # Verificar padrões regex
                if rule.regex_patterns:
                    for pattern in rule.regex_patterns:
                        if re.search(pattern, content, re.IGNORECASE):
                            issues.append({
                                "issue_type": rule.rule_name,
                                "description": rule.description,
                                "severity": rule.severity,
                                "suggested_action": f"Verificar conformidade com {rule.category}"
                            })
                            break
        except Exception as e:
            logger.exception(f"Error applying legal rules: {e}")
        return issues
    
    async def _combine_results(self, gpt_result: Dict[str, Any], legal_issues: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Combinar resultados da IA e regras locais e recalcular score."""
        all_issues = gpt_result.get('potential_issues', []) + legal_issues
        
        high_severity_count = sum(1 for issue in all_issues if str(issue.get('severity')).lower() == 'high')
        medium_severity_count = sum(1 for issue in all_issues if str(issue.get('severity')).lower() == 'medium')
        
        adjusted_risk_score = gpt_result.get('risk_score', 50)
        try:
            adjusted_risk_score = float(adjusted_risk_score)
        except Exception:
            adjusted_risk_score = 50.0
        adjusted_risk_score += high_severity_count * 15
        adjusted_risk_score += medium_severity_count * 8
        adjusted_risk_score = min(100, adjusted_risk_score)
        
        if adjusted_risk_score >= 80:
            risk_level = "critical"
        elif adjusted_risk_score >= 60:
            risk_level = "high"
        elif adjusted_risk_score >= 40:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        return {
            **gpt_result,
            'risk_score': adjusted_risk_score,
            'risk_level': risk_level,
            'potential_issues': all_issues
        }
