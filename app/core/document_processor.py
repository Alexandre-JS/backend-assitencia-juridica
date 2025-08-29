import re
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class DocumentProcessor:
    def __init__(self):
        self.contract_patterns = {
            'parties': [
                r'CONTRATANTE:\s*([^\n]+)',
                r'CONTRATADO:\s*([^\n]+)',
                r'(?:empresa|pessoa)\s+([A-Z][^,\n]+)',
            ],
            'values': [
                r'R?\$\s*(?:[\d,.]+)',
                r'(?:\d{1,3}(?:\.\d{3})*(?:,\d{2})?)',
            ],
            'dates': [
                r'\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4}',
                r'\d{1,2}\s+de\s+[a-záçãõü]+\s+de\s+\d{4}',
            ],
            'clauses': [
                r'CLÁUSULA\s+\d+[ªº]?\s*[-:]?\s*([^\n]+)',
                r'Cláusula\s+\d+[ªº]?\s*[-:]?\s*([^\n]+)',
            ],
            'penalties': [
                r'multa.*?(\d+(?:,\d+)?)\s*%',
                r'penalidade.*?(\d+(?:,\d+)?)\s*%',
                r'juros.*?(\d+(?:,\d+)?)\s*%',
            ],
            'deadlines': [
                r'prazo.*?(\d+)\s*dias?',
                r'(?:até|em)\s+(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})',
            ]
        }
        
        self.risk_indicators = {
            'high_risk': [
                'exclusão.*?responsabilidade',
                'multa.*?([5-9]|[1-9][0-9])\s*%',
                'irrevogável',
                'irretratável',
                'foro.*?(?!sede|domicílio)',
            ],
            'medium_risk': [
                'renovação.*?automática',
                'rescisão.*?judicial',
                'multa.*?([3-4])\s*%',
            ],
            'compliance_issues': [
                'sem.*?garantia',
                'isent[oa].*?responsabilidade',
                'prazo.*?indeterminado',
            ]
        }
    
    def analyze_document_structure(self, text: str, document_type: str = "contract") -> Dict[str, Any]:
        """Analisar estrutura do documento"""
        
        analysis = {
            "document_type": document_type,
            "word_count": len(text.split()),
            "char_count": len(text),
            "line_count": len(text.split('\n')),
            "extracted_elements": {},
            "structure_score": 0.0,
            "completeness_indicators": {}
        }
        
        if document_type == "contract":
            analysis.update(self._analyze_contract_structure(text))
        elif document_type == "legal_opinion":
            analysis.update(self._analyze_legal_opinion_structure(text))
        
        return analysis
    
    def _analyze_contract_structure(self, text: str) -> Dict[str, Any]:
        """Analisar estrutura específica de contrato"""
        
        extracted = {}
        
        # Extrair partes do contrato
        parties = []
        for pattern in self.contract_patterns['parties']:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                parties.append(match.group(1).strip())
        extracted['parties'] = list(set(parties))
        
        # Extrair valores monetários
        values = []
        for pattern in self.contract_patterns['values']:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                values.append(match.group(0).strip())
        extracted['monetary_values'] = values
        
        # Extrair datas
        dates = []
        for pattern in self.contract_patterns['dates']:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                dates.append(match.group(0).strip())
        extracted['dates'] = dates
        
        # Extrair cláusulas
        clauses = []
        for pattern in self.contract_patterns['clauses']:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE)
            for match in matches:
                clauses.append({
                    "title": match.group(1).strip(),
                    "full_match": match.group(0).strip(),
                    "position": match.start()
                })
        extracted['clauses'] = clauses
        
        # Analisar penalidades
        penalties = []
        for pattern in self.contract_patterns['penalties']:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                try:
                    percentage = float(match.group(1).replace(',', '.'))
                    penalties.append({
                        "percentage": percentage,
                        "context": match.group(0),
                        "risk_level": "high" if percentage > 2 else "medium" if percentage > 1 else "low"
                    })
                except Exception:
                    pass
        extracted['penalties'] = penalties
        
        # Calcular score de completude
        completeness = self._calculate_contract_completeness(extracted, text)
        
        return {
            "extracted_elements": extracted,
            "completeness_indicators": completeness,
            "structure_score": completeness.get('overall_score', 0.0)
        }
    
    def _calculate_contract_completeness(self, extracted: Dict, text: str) -> Dict[str, Any]:
        """Calcular completude do contrato"""
        
        indicators = {
            "has_parties": len(extracted.get('parties', [])) >= 2,
            "has_object": bool(re.search(r'objeto|finalidade', text, re.IGNORECASE)),
            "has_value": len(extracted.get('monetary_values', [])) > 0,
            "has_payment_terms": bool(re.search(r'pagamento|valor', text, re.IGNORECASE)),
            "has_deadline": bool(re.search(r'prazo|data|término', text, re.IGNORECASE)),
            "has_obligations": bool(re.search(r'obrig|dever|compromet', text, re.IGNORECASE)),
            "has_penalties": len(extracted.get('penalties', [])) > 0,
            "has_termination": bool(re.search(r'rescisão|término|extinção', text, re.IGNORECASE)),
            "has_governing_law": bool(re.search(r'foro|legislação|lei', text, re.IGNORECASE)),
            "has_signatures": bool(re.search(r'assinat|testemun', text, re.IGNORECASE))
        }
        
        # Calcular score geral
        total_indicators = len(indicators)
        met_indicators = sum(indicators.values())
        overall_score = (met_indicators / total_indicators) * 100 if total_indicators else 0.0
        
        return {
            **indicators,
            "met_indicators": met_indicators,
            "total_indicators": total_indicators,
            "overall_score": overall_score
        }
    
    def identify_risk_factors(self, text: str) -> Dict[str, Any]:
        """Identificar fatores de risco no documento"""
        
        risks = {
            "high_risk_issues": [],
            "medium_risk_issues": [],
            "compliance_issues": [],
            "overall_risk_score": 0,
            "risk_level": "low"
        }
        
        # Identificar riscos altos
        for pattern in self.risk_indicators['high_risk']:
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            for match in matches:
                risks["high_risk_issues"].append({
                    "pattern": pattern,
                    "match": match.group(0),
                    "context": text[max(0, match.start()-50):match.end()+50],
                    "position": match.start()
                })
        
        # Identificar riscos médios
        for pattern in self.risk_indicators['medium_risk']:
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            for match in matches:
                risks["medium_risk_issues"].append({
                    "pattern": pattern,
                    "match": match.group(0),
                    "context": text[max(0, match.start()-50):match.end()+50],
                    "position": match.start()
                })
        
        # Identificar questões de compliance
        for pattern in self.risk_indicators['compliance_issues']:
            matches = list(re.finditer(pattern, text, re.IGNORECASE))
            for match in matches:
                risks["compliance_issues"].append({
                    "pattern": pattern,
                    "match": match.group(0),
                    "context": text[max(0, match.start()-50):match.end()+50],
                    "position": match.start()
                })
        
        # Calcular score de risco
        high_count = len(risks["high_risk_issues"])
        medium_count = len(risks["medium_risk_issues"])
        compliance_count = len(risks["compliance_issues"])
        
        risk_score = (high_count * 30) + (medium_count * 15) + (compliance_count * 10)
        risk_score = min(100, risk_score)  # Cap at 100
        
        # Determinar nível de risco
        if risk_score >= 70:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 25:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        risks.update({
            "overall_risk_score": risk_score,
            "risk_level": risk_level
        })
        
        return risks
    
    def extract_key_clauses(self, text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Extrair cláusulas-chave do documento"""
        
        key_clauses = []
        
        # Padrões para identificar cláusulas importantes
        important_patterns = [
            (r'CLÁUSULA.*?(?:PAGAMENTO|VALOR|PREÇO).*?([^\n]*(?:\n[^\n]*){0,3})', 'payment', 'high'),
            (r'CLÁUSULA.*?(?:RESCISÃO|TÉRMINO|EXTINÇÃO).*?([^\n]*(?:\n[^\n]*){0,3})', 'termination', 'high'),
            (r'CLÁUSULA.*?(?:MULTA|PENALIDADE).*?([^\n]*(?:\n[^\n]*){0,3})', 'penalty', 'high'),
            (r'CLÁUSULA.*?(?:PRAZO|DATA|VIGÊNCIA).*?([^\n]*(?:\n[^\n]*){0,3})', 'deadline', 'medium'),
            (r'CLÁUSULA.*?(?:RESPONSABILIDADE|OBRIGAÇÃO).*?([^\n]*(?:\n[^\n]*){0,3})', 'responsibility', 'medium'),
            (r'CLÁUSULA.*?(?:FORO|JURISDIÇÃO).*?([^\n]*(?:\n[^\n]*){0,3})', 'jurisdiction', 'low'),
        ]
        
        for pattern, category, importance in important_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            for match in matches:
                clause_text = match.group(0).strip()
                if len(clause_text) > 20:  # Filtrar cláusulas muito curtas
                    key_clauses.append({
                        "clause_text": clause_text[:500],  # Limitar tamanho
                        "category": category,
                        "importance": importance,
                        "line_number": text[:match.start()].count('\n') + 1,
                        "position": match.start()
                    })
        
        # Ordenar por importância e posição
        importance_order = {'high': 3, 'medium': 2, 'low': 1}
        key_clauses.sort(key=lambda x: (importance_order.get(x['importance'], 1), -x['position']), reverse=True)
        
        return key_clauses[:limit]
    
    def _analyze_legal_opinion_structure(self, text: str) -> Dict[str, Any]:
        """Analisar estrutura de parecer jurídico"""
        
        # Padrões específicos para pareceres
        opinion_patterns = {
            'introduction': r'(?:PARECER|CONSULTA|ANÁLISE).*?(?:\n.*?){0,5}',
            'legal_basis': r'(?:FUNDAMENT|BASE LEGAL|LEGISLAÇÃO).*?(?:\n.*?){0,10}',
            'analysis': r'(?:ANÁLISE|EXAME|CONSIDERAÇÕES).*?(?:\n.*?){0,15}',
            'conclusion': r'(?:CONCLUSÃO|PARECER FINAL|ENTENDIMENTO).*?(?:\n.*?){0,10}',
        }
        
        extracted = {}
        for key, pattern in opinion_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE | re.DOTALL)
            if match:
                extracted[key] = match.group(0).strip()[:300]  # Limitar tamanho
        
        # Calcular completude do parecer
        completeness_score = (len(extracted) / len(opinion_patterns)) * 100 if opinion_patterns else 0.0
        
        return {
            "extracted_elements": extracted,
            "structure_score": completeness_score,
            "document_sections": list(extracted.keys())
        }
