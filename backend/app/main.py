"""Aplicação FastAPI do Sistema de Eventos Acadêmicos.

Aluno: Victor Ricardo Batista de Araújo
Curso: Análise e Desenvolvimento de Sistemas (ADS)

Este arquivo monta a aplicação: cria as tabelas quando o servidor sobe,
registra o tratador de erros de negócio e liga os routers.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
import os
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api.v1.api import api_router
from .api.v1.routers import info
from .core.config import settings
from .database.session import init_db
from .services.errors import ServiceError
from .services.security_service import cleanup_expired_security_records

DESCRIPTION = """
API acadêmica para cadastro de **usuários**, **cursos** e **eventos**, com inscrições,
controle de presença, certificados e indicadores administrativos.

### Como usar
1. Cadastre-se em `POST /api/v1/usuarios` (informe e-mail e senha);
2. Faça login em `POST /api/v1/auth/login` e copie o `access_token`;
3. Clique em **Authorize**, cole somente o `access_token` (sem escrever `Bearer `)
   e confirme para acessar as rotas protegidas.

### Conta de demonstração
Use `victor.araujo@faculdade.edu` / `admin123` para testar as operações de gestão.
Também existem contas de professor e de aluno descritas no README; o banco vem
populado com cadastros de demonstração para testar os fluxos completos.

As rotas protegidas são identificadas com o cadeado e exigem um token JWT
no cabeçalho `Authorization: Bearer <token>`.
"""

OPENAPI_TAGS = [
    {"name": "Informações", "description": "Boas-vindas, estado da API e regras do sistema."},
    {"name": "Autenticação", "description": "Login e identificação do usuário autenticado."},
    {"name": "Usuários", "description": "Cadastro e consulta de alunos, professores e administradores."},
    {"name": "Cursos", "description": "Catálogo de cursos e coordenações acadêmicas."},
    {"name": "Eventos", "description": "Criação, consulta, busca e manutenção de eventos."},
    {"name": "Inscrições", "description": "Inscrições, cancelamentos, presença e certificados."},
    {"name": "Painel", "description": "Resumo das atividades do usuário autenticado."},
    {"name": "Relatórios", "description": "Indicadores gerais disponíveis para administradores."},
]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Executa na subida e na descida do servidor.

    Troquei o antigo `@app.on_event("startup")` (que está descontinuado no
    FastAPI) pelo `lifespan`, que é a forma recomendada atualmente.
    """
    init_db()
    cleanup_expired_security_records()
    if settings.seed_on_startup:
        # Import feito aqui dentro para não pesar a subida da API.
        from .database.seed import populate_database

        populate_database()
    yield


app = FastAPI(
    title=settings.project_name,
    description=DESCRIPTION,
    version=settings.version,
    contact={"name": settings.author},
    openapi_tags=OPENAPI_TAGS,
    swagger_ui_parameters={
        "displayRequestDuration": True,
        "filter": True,
        "docExpansion": "none",
    },
    lifespan=lifespan,
)

# O frontend Next.js roda em outra origem (porta 3000) durante o desenvolvimento.
# Sem CORS, o navegador bloqueia os fetches para a API na porta 8000.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        *(
            origin.strip()
            if origin.strip().startswith(("http://", "https://"))
            else f"https://{origin.strip()}"
            for origin in os.getenv("EVENTOS_CORS_ORIGIN", "").split(",")
            if origin.strip()
        ),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    """Cabeçalhos simples contra clickjacking, sniffing e exposição indevida."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "img-src 'self' data:; connect-src 'self' http://localhost:8000 http://127.0.0.1:8000; "
        "frame-ancestors 'none'"
    )
    if request.url.scheme == "https":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(ServiceError)
async def service_error_handler(request: Request, exc: ServiceError) -> JSONResponse:
    """Transforma qualquer erro de regra de negócio em uma resposta JSON."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


# Rotas de apresentação continuam na raiz (compatibilidade com a atividade).
app.include_router(info.router)

# Rotas do sistema, agora versionadas em /api/v1.
app.include_router(api_router, prefix=settings.api_prefix)
