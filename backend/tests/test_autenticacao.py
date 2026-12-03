"""Testes de AUTENTICAÇÃO (quem é você?).

Tudo aqui que dá errado tem que voltar 401, porque o sistema não conseguiu
confirmar a identidade de quem fez a requisição.
"""
from __future__ import annotations

from api_certificados_coding.backend.app.core.security import create_access_token

from .conftest import API, SENHA_PADRAO


def test_login_valido_devolve_token_sem_expor_senha(client, usuarios):
    resposta = client.post(
        f"{API}/auth/login", json={"email": "aluno@teste.edu", "password": SENHA_PADRAO}
    )
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["token_type"].lower() == "bearer"
    assert corpo["access_token"].count(".") == 2  # formato JWT: header.payload.assinatura
    assert corpo["user"]["role"] == "participante"
    assert "password" not in str(corpo) and "password_hash" not in corpo["user"]


def test_login_com_senha_errada_retorna_401(client, usuarios):
    resposta = client.post(
        f"{API}/auth/login", json={"email": "aluno@teste.edu", "password": "errada123"}
    )
    assert resposta.status_code == 401


def test_email_inexistente_e_senha_errada_tem_a_mesma_mensagem(client, usuarios):
    """Não dá pra descobrir quais e-mails existem olhando a mensagem de erro."""
    senha_errada = client.post(
        f"{API}/auth/login", json={"email": "aluno@teste.edu", "password": "errada123"}
    )
    email_inexistente = client.post(
        f"{API}/auth/login", json={"email": "ninguem@teste.edu", "password": "errada123"}
    )
    assert senha_errada.status_code == email_inexistente.status_code == 401
    assert senha_errada.json()["detail"] == email_inexistente.json()["detail"]


def test_login_bloqueia_depois_de_cinco_erros(client, usuarios):
    for _ in range(5):
        client.post(f"{API}/auth/login", json={"email": "aluno@teste.edu", "password": "errada1"})
    # Mesmo com a senha certa, a conta fica bloqueada por um tempo.
    resposta = client.post(
        f"{API}/auth/login", json={"email": "aluno@teste.edu", "password": SENHA_PADRAO}
    )
    assert resposta.status_code == 401
    assert "tentativas" in resposta.json()["detail"].lower()


def test_rota_protegida_sem_token_retorna_401_com_www_authenticate(client, usuarios):
    resposta = client.get(f"{API}/auth/me")
    assert resposta.status_code == 401
    assert resposta.headers["WWW-Authenticate"] == "Bearer"


def test_token_adulterado_retorna_401(client, headers):
    token = headers["aluno"]["Authorization"].split()[1]
    cabecalho, payload, assinatura = token.split(".")
    adulterado = f"{cabecalho}.{payload}.{assinatura[:-3]}abc"
    resposta = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {adulterado}"})
    assert resposta.status_code == 401


def test_token_expirado_retorna_401(client, usuarios):
    expirado = create_access_token(usuarios["aluno"]["id"], expires_minutes=-1)
    resposta = client.get(f"{API}/auth/me", headers={"Authorization": f"Bearer {expirado}"})
    assert resposta.status_code == 401


def test_esquema_diferente_de_bearer_retorna_401(client, usuarios):
    resposta = client.get(f"{API}/auth/me", headers={"Authorization": "Basic YWx1bm86c2VuaGE="})
    assert resposta.status_code == 401


def test_token_valido_identifica_o_usuario(client, headers, usuarios):
    resposta = client.get(f"{API}/auth/me", headers=headers["professor"])
    assert resposta.status_code == 200
    assert resposta.json()["id"] == usuarios["professor"]["id"]


def test_logout_revoga_o_token(client, headers):
    assert client.get(f"{API}/auth/me", headers=headers["aluno"]).status_code == 200
    assert client.post(f"{API}/auth/logout", headers=headers["aluno"]).status_code == 204
    # O mesmo token não serve mais.
    depois = client.get(f"{API}/auth/me", headers=headers["aluno"])
    assert depois.status_code == 401
    assert "revogado" in depois.json()["detail"].lower()


def test_conta_desativada_perde_acesso_mesmo_com_token_antigo(client, headers, usuarios):
    """Bug da 1ª parcial: algumas rotas ainda aceitavam o token de conta desativada."""
    aluno_id = usuarios["aluno"]["id"]
    desativar = client.delete(f"{API}/usuarios/{aluno_id}", headers=headers["admin"])
    assert desativar.status_code == 200

    for rota in ("/auth/me", "/dashboard", "/inscricoes"):
        resposta = client.get(f"{API}{rota}", headers=headers["aluno"])
        assert resposta.status_code == 401, rota

    novo_login = client.post(
        f"{API}/auth/login", json={"email": "aluno@teste.edu", "password": SENHA_PADRAO}
    )
    assert novo_login.status_code == 401


def test_token_de_usuario_que_nao_existe_retorna_401(client, usuarios):
    token = create_access_token(99999)
    resposta = client.get(f"{API}/dashboard", headers={"Authorization": f"Bearer {token}"})
    assert resposta.status_code == 401


def test_trocar_senha(client, headers, login):
    errada = client.post(
        f"{API}/auth/change-password",
        headers=headers["aluno"],
        json={"current_password": "naoeessa1", "new_password": "novaSenha1"},
    )
    # Usuário está logado, só errou o campo: 400 e não 401.
    assert errada.status_code == 400

    certa = client.post(
        f"{API}/auth/change-password",
        headers=headers["aluno"],
        json={"current_password": SENHA_PADRAO, "new_password": "novaSenha1"},
    )
    assert certa.status_code == 204
    assert login("aluno@teste.edu", "novaSenha1")["Authorization"].startswith("Bearer ")
