from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import logging

from app.config import settings
from app.database import engine, Base
from app.auth.routes import router as auth_router
from app.documents.routes import router as documents_router
# from app.analysis.routes import router as analysis_router
# from app.marketplace.routes import router as marketplace_router

# Configurar logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Iniciando Assistente Jurídico API...")
    # Criar tabelas se não existirem
    # Base.metadata.create_all(bind=engine)
    yield
    # Shutdown
    logger.info("Finalizando API...")

app = FastAPI(
    title="Assistente Jurídico IA API",
    description="API para análise inteligente de documentos jurídicos",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rotas
app.include_router(auth_router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(documents_router, prefix="/api/v1/documents", tags=["Documents"])
# app.include_router(analysis_router, prefix="/api/v1/analysis", tags=["Analysis"])
# app.include_router(marketplace_router, prefix="/api/v1/marketplace", tags=["Marketplace"])

@app.get("/")
async def root():
    return {"message": "Assistente Jurídico IA API", "version": "1.0.0"}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}
