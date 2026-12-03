"""Diferença entre 401 Unauthorized e 403 Forbidden.

Regra que segui em todo o projeto:
- 401 -> o servidor não sabe quem você é (falta token ou ele não vale).
- 403 -> o servidor sabe quem você é, mas você não pode fazer isso.

Para cada endpoint abaixo testo os três casos: sem token (401), perfil errado
(403) e perfil certo (sucesso). Assim fica claro que o 403 só aparece DEPOIS
que a autenticação deu certo.
"""
from __future__ import annotations

import pytest

from .conftest import API

TOKEN_INVALIDO = {"Authorization": "Bearer isso.nao.vale"}

CASOS = [
    # (método, rota, corpo, perfil sem permissão, perfil com permissão, status de sucesso)
    ("GET", "/relatorios/resumo", None, "professor", "admin", 200),
    ("POST", "/cursos", {"name": "Redes", "code": "RD"}, "aluno", "professor", 201),
    ("POST", "/usuarios", {"name": "Prof X", "email": "x@teste.edu",
                           "password": "senha123", "role": "professor"}, "professor", "admin", 201),
    ("GET", "/usuarios?role=admin", None, None, "professor", 200),
]


@pytest.mark.parametrize(
    "metodo, rota, corpo, sem_permissao, com_permissao, sucesso",
    CASOS,
    ids=[f"{caso[0]} {caso[1]}" for caso in CASOS],
)
def test_sem_token_401_perfil_errado_403_perfil_certo_ok(
    client, headers, metodo, rota, corpo, sem_permissao, com_permissao, sucesso
):
    sem_token = client.request(metodo, API + rota, json=corpo)
    assert sem_token.status_code == 401
    assert sem_token.headers["WWW-Authenticate"] == "Bearer"

    invalido = client.request(metodo, API + rota, json=corpo, headers=TOKEN_INVALIDO)
    assert invalido.status_code == 401

    if sem_permissao:
        proibido = client.request(metodo, API + rota, json=corpo, headers=headers[sem_permissao])
        assert proibido.status_code == 403
        # 403 não pede para logar de novo, então não manda WWW-Authenticate.
        assert "WWW-Authenticate" not in proibido.headers

    permitido = client.request(metodo, API + rota, json=corpo, headers=headers[com_permissao])
    assert permitido.status_code == sucesso, permitido.text


def test_token_invalido_ganha_do_403(client, headers):
    """Com token inválido não importa o perfil: é 401, nunca 403."""
    resposta = client.get(f"{API}/relatorios/resumo", headers=TOKEN_INVALIDO)
    assert resposta.status_code == 401


def test_cadastro_de_professor_sem_login_e_401_e_com_aluno_e_403(client, headers):
    corpo = {"name": "Prof Y", "email": "y@teste.edu", "password": "senha123", "role": "professor"}
    assert client.post(f"{API}/usuarios", json=corpo).status_code == 401
    assert client.post(f"{API}/usuarios", json=corpo, headers=headers["aluno"]).status_code == 403
    # Já cadastro de participante continua público.
    corpo.update(role="participante", email="z@teste.edu")
    assert client.post(f"{API}/usuarios", json=corpo).status_code == 201


def test_mensagens_de_erro_sao_diferentes(client, headers):
    nao_autenticado = client.get(f"{API}/relatorios/resumo").json()["detail"]
    sem_permissao = client.get(f"{API}/relatorios/resumo", headers=headers["aluno"]).json()["detail"]
    assert "autenticação" in nao_autenticado.lower()
    assert "permissão" in sem_permissao.lower()
