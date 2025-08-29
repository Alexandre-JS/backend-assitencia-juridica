"""
Script de gerenciamento do Assistente Jurídico IA

Uso:
    python manage.py init_db      # Criar banco e tabelas
    python manage.py create_superuser  # Criar usuário admin
    python manage.py populate_rules    # Popular regras legais
    python manage.py test_ai          # Testar conexão IA
"""

import sys
import asyncio
from sqlalchemy.orm import Session
from app.database import engine, SessionLocal, Base
from app.auth.models import User
from app.analysis.models import LegalRule
from app.core.security import get_password_hash
from app.analysis.services import AIAnalysisService

def init_db():
    """Inicializar banco de dados"""
    print("🗃️  Criando tabelas do banco de dados...")
    Base.metadata.create_all(bind=engine)
    print("✅ Banco de dados inicializado!")

def create_superuser():
    """Criar usuário administrador"""
    db = SessionLocal()
    try:
        print("👤 Criando usuário administrador...")
        
        email = input("Email do admin: ")
        password = input("Senha: ")
        full_name = input("Nome completo: ")
        
        # Verificar se já existe
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            print("❌ Usuário já existe!")
            return
        
        user = User(
            email=email,
            hashed_password=get_password_hash(password),
            full_name=full_name,
            is_superuser=True,
            is_active=True
        )
        
        db.add(user)
        db.commit()
        print(f"✅ Usuário administrador {email} criado com sucesso!")
        
    finally:
        db.close()

def populate_legal_rules():
    """Popular regras legais básicas"""
    db = SessionLocal()
    try:
        print("⚖️  Populando regras legais...")
        
        rules = [
            {
                "category": "contract",
                "rule_name": "Cláusula Abusiva - Multa Excessiva",
                "description": "Multa superior a 2% ao mês pode ser considerada abusiva conforme CDC",
                "severity": "high",
                "keywords": ["multa", "penalidade", "percentual", "juros"],
                "regex_patterns": [r"multa.*?([3-9]|[1-9][0-9])%", r"penalidade.*?([3-9]|[1-9][0-9])%"]
            },
            {
                "category": "contract",
                "rule_name": "Foro de Eleição",
                "description": "Verificar se cláusula de foro está adequada e não é abusiva",
                "severity": "medium",
                "keywords": ["foro", "competente", "jurisdição", "comarca"],
                "regex_patterns": [r"foro.*?(competente|eleito)", r"jurisdição"]
            },
            {
                "category": "labor",
                "rule_name": "Jornada de Trabalho Excessiva",
                "description": "Jornada superior a 8h/dia ou 44h/semana requer justificativa legal",
                "severity": "high",
                "keywords": ["jornada", "horas", "trabalho", "expediente"],
                "regex_patterns": [r"jornada.*?([9-9]|[1-9][0-9]).*?horas", r"([4-9][5-9]|[5-9][0-9]).*?horas.*?semana"]
            },
            {
                "category": "consumer",
                "rule_name": "Cláusula de Exclusão de Responsabilidade",
                "description": "Cláusulas que excluem totalmente a responsabilidade podem ser abusivas",
                "severity": "high",
                "keywords": ["exclusão", "responsabilidade", "isento", "isenta"],
                "regex_patterns": [r"exclu[íi].*?responsabilidade", r"isent[oa].*?responsabilidade"]
            },
            {
                "category": "tax",
                "rule_name": "Responsabilidade Tributária",
                "description": "Verificar adequada distribuição de responsabilidade tributária",
                "severity": "medium",
                "keywords": ["tributo", "imposto", "responsabilidade tributária", "ICMS", "ISS"],
                "regex_patterns": [r"responsabilidade.*?tributária", r"tributos.*?devidos"]
            }
        ]
        
        for rule_data in rules:
            existing = db.query(LegalRule).filter(
                LegalRule.rule_name == rule_data["rule_name"]
            ).first()
            
            if not existing:
                rule = LegalRule(**rule_data)
                db.add(rule)
        
        db.commit()
        print(f"✅ {len(rules)} regras legais adicionadas!")
        
    finally:
        db.close()

async def test_ai_connection():
    """Testar conexão com serviços de IA"""
    print("🤖 Testando conexão com serviços de IA...")
    
    ai_service = AIAnalysisService()
    
    # Teste básico
    test_content = """
    CONTRATO DE PRESTAÇÃO DE SERVIÇOS
    
    Cláusula 1: Em caso de atraso no pagamento, será aplicada multa de 15% ao mês.
    Cláusula 2: Fica eleito o foro da cidade de São Paulo.
    """
    
    try:
        result = await ai_service._analyze_with_gpt4(test_content)
        print("✅ Conexão com IA funcionando!")
        print(f"📊 Score de risco: {result.get('risk_score', 'N/A')}")
        print(f"🎯 Nível de risco: {result.get('risk_level', 'N/A')}")
        
    except Exception as e:
        print(f"❌ Erro na conexão com IA: {e}")
        print("💡 Verifique se a OPENAI_API_KEY está configurada no .env")

def show_help():
    """Mostrar ajuda"""
    print("""
🏗️  Assistente Jurídico IA - Gerenciamento

Comandos disponíveis:
    init_db           Criar banco e tabelas
    create_superuser  Criar usuário administrador  
    populate_rules    Popular regras legais básicas
    test_ai          Testar conexão com IA
    help             Mostrar esta ajuda

Exemplo:
    python manage.py init_db
    python manage.py create_superuser
    """)

def main():
    if len(sys.argv) < 2:
        show_help()
        return
    
    command = sys.argv[1]
    
    if command == "init_db":
        init_db()
    elif command == "create_superuser":
        create_superuser()
    elif command == "populate_rules":
        populate_legal_rules()
    elif command == "test_ai":
        asyncio.run(test_ai_connection())
    elif command == "help":
        show_help()
    else:
        print(f"❌ Comando '{command}' não reconhecido.")
        show_help()

if __name__ == "__main__":
    main()
