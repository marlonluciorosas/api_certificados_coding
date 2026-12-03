"""Configuração do Pytest e fixtures compartilhadas.

O pytest carrega este arquivo ANTES dos testes. Por isso dá tempo de apontar a
aplicação para um banco temporário: os testes nunca mexem no `eventos.db` que
é usado na apresentação.

Fixtures principais (é só colocar o nome como parâmetro do teste):

    client    -> TestClient da API
    usuarios  -> admin, professor, outro_professor, aluno e outro_aluno
    headers   -> cabeçalho Authorization de cada perfil (login de verdade)
    curso     -> curso ADS cadastrado pelo admin
    evento    -> evento futuro do professor
    inscricao -> inscrição do aluno no evento
"""
from __future__ import annotations

import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Precisa vir antes de importar o app, porque o config.py lê o ambiente na
# hora do import.
TEST_DATABASE_PATH = Path(tempfile.gettempdir()) / "eventos_api_testes.sqlite3"
os.environ["EVENTOS_DB_PATH"] = str(TEST_DATABASE_PATH)
os.environ["EVENTOS_SEED_ON_STARTUP"] = "false"
os.environ["EVENTOS_PASSWORD_ITERATIONS"] = "1000"  # hash mais leve = testes rápidos

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from api_certificados_coding.backend.app.database.session import clear_database, init_db  # noqa: E402
from api_certificados_coding.backend.app.main import app  # noqa: E402
from app.services import user_service  # noqa: E402

API = "/api/v1"
SENHA_PADRAO = "senha123"

# Usuários base de todos os testes. Os perfis privilegiados são criados direto
# no service (como uma carga inicial), porque o cadastro público só cria
# participante.
USUARIOS_BASE = {
    "admin": ("Admin Teste", "admin@teste.edu", "admin"),
    "professor": ("Professora Responsável", "prof@teste.edu", "professor"),
    "outro_professor": ("Outro Professor", "outro.prof@teste.edu", "professor"),
    "aluno": ("Aluno Teste", "aluno@teste.edu", "participante"),
    "outro_aluno": ("Outra Aluna", "outra.aluna@teste.edu", "participante"),
}


def daqui_a(dias: float = 0, horas: float = 0) -> str:
    """Data no futuro já no formato ISO que a API espera."""
    return (datetime.now(timezone.utc) + timedelta(days=dias, hours=horas)).isoformat()


@pytest.fixture(scope="session")
def client():
    init_db()
    with TestClient(app) as test_client:  # o "with" dispara o lifespan
        yield test_client


@pytest.fixture
def banco_limpo(client):
    """Zera o banco antes do teste (cada teste começa do mesmo ponto)."""
    clear_database()
    yield


@pytest.fixture
def usuarios(banco_limpo) -> dict[str, dict]:
    criados = {}
    for chave, (nome, email, perfil) in USUARIOS_BASE.items():
        user = user_service.create_user(
            name=nome, email=email, password=SENHA_PADRAO, role=perfil
        )
        criados[chave] = {"id": user.id, "email": email, "role": perfil, "senha": SENHA_PADRAO}
    return criados


@pytest.fixture
def login(client):
    """Função que faz login e devolve o cabeçalho pronto."""

    def _login(email: str, senha: str = SENHA_PADRAO) -> dict[str, str]:
        resposta = client.post(f"{API}/auth/login", json={"email": email, "password": senha})
        assert resposta.status_code == 200, resposta.text
        return {"Authorization": f"Bearer {resposta.json()['access_token']}"}

    return _login


@pytest.fixture
def headers(usuarios, login) -> dict[str, dict]:
    """Cabeçalho de cada perfil. A chave 'anonimo' é a requisição sem token."""
    resultado = {chave: login(dados["email"]) for chave, dados in usuarios.items()}
    resultado["anonimo"] = {}
    return resultado


@pytest.fixture
def curso(client, headers) -> dict:
    resposta = client.post(
        f"{API}/cursos",
        headers=headers["admin"],
        json={"name": "Análise e Desenvolvimento de Sistemas", "code": "ADS"},
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def novo_evento(client, headers, usuarios, curso, *, dono="professor", capacidade=10, **extra):
    """Cria um evento futuro com o professor indicado como responsável."""
    corpo = {
        "title": "Semana de Tecnologia",
        "description": "Palestras e oficinas.",
        "start_at": daqui_a(dias=5),
        "location": "Auditório",
        "capacity": capacidade,
        "duration_hours": 4,
        "responsible_id": usuarios[dono]["id"],
        "course_id": curso["id"],
    }
    corpo.update(extra)
    resposta = client.post(f"{API}/eventos", headers=headers[dono], json=corpo)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


@pytest.fixture
def evento(client, headers, usuarios, curso) -> dict:
    return novo_evento(client, headers, usuarios, curso)


@pytest.fixture
def evento_outro_professor(client, headers, usuarios, curso) -> dict:
    return novo_evento(
        client, headers, usuarios, curso, dono="outro_professor", title="Evento do colega"
    )


@pytest.fixture
def inscricao(client, headers, usuarios, evento) -> dict:
    resposta = client.post(
        f"{API}/inscricoes",
        headers=headers["aluno"],
        json={"user_id": usuarios["aluno"]["id"], "event_id": evento["id"]},
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()
