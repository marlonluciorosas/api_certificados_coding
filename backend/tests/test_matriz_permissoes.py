"""Testa a MATRIZ DE PERMISSÕES célula por célula.

A tabela MATRIZ abaixo é a mesma do arquivo MATRIZ_PERMISSOES.md. Cada linha é
um endpoint e cada coluna é um perfil. O pytest transforma cada célula em um
teste separado (parametrize), então no `pytest -v` aparece, por exemplo:

    test_matriz[DELETE /eventos/{evento_livre} | outro_professor -> 403] PASSED

Perfis usados:
    anonimo          sem token nenhum
    aluno            participante dono da inscrição
    outro_aluno      participante que NÃO é dono de nada no cenário
    professor        professor responsável pelos eventos do cenário
    outro_professor  professor que não é responsável pelos eventos
    admin            administrador

Como ler os códigos:
    401 = não autenticado | 403 = autenticado sem permissão
    200/201/204 = permitido
    400/409 = passou na autorização, mas caiu numa regra de negócio
"""
from __future__ import annotations

import pytest

from api_certificados_coding.backend.app.database.session import get_connection
from api_certificados_coding.backend.app.services.access_control import ROLE_PERMISSIONS, Permission

from .conftest import API, novo_evento

PERFIS = ("anonimo", "aluno", "outro_aluno", "professor", "outro_professor", "admin")

# (método, rota, corpo, esperado para cada perfil na ordem de PERFIS)
# O corpo é uma função porque alguns campos dependem do cenário (ids) ou de
# quem está fazendo a requisição ("eu").
MATRIZ = [
    # ---------------------------------------------------------- públicas
    ("GET", "/eventos", None, (200, 200, 200, 200, 200, 200)),
    ("GET", "/cursos", None, (200, 200, 200, 200, 200, 200)),
    # --------------------------------------------------- qualquer logado
    ("GET", "/auth/me", None, (401, 200, 200, 200, 200, 200)),
    ("GET", "/auth/permissoes", None, (401, 200, 200, 200, 200, 200)),
    ("GET", "/dashboard", None, (401, 200, 200, 200, 200, 200)),
    # -------------------------------------------------- usuários
    ("GET", "/usuarios/{outro_aluno}", None, (401, 403, 200, 200, 200, 200)),
    ("PATCH", "/usuarios/{aluno}", lambda c: {"department": "ADS"},
     (401, 200, 403, 403, 403, 200)),
    ("POST", "/usuarios", lambda c: {
        "name": "Professor Novo", "email": "novo.prof@teste.edu",
        "password": "senha123", "role": "professor"},
     (401, 403, 403, 403, 403, 201)),
    ("DELETE", "/usuarios/{outro_aluno}", None, (401, 403, 403, 403, 403, 200)),
    # -------------------------------------------------- cursos e eventos
    ("POST", "/cursos", lambda c: {"name": "Banco de Dados", "code": "BD"},
     (401, 403, 403, 201, 201, 201)),
    ("POST", "/eventos", lambda c: {
        "title": "Oficina", "description": "Teste da matriz.", "start_at": c["futuro"],
        "location": "Lab 3", "capacity": 15, "duration_hours": 2,
        "responsible_id": c["eu"], "course_id": c["curso"]},
     (401, 403, 403, 201, 201, 201)),
    ("PATCH", "/eventos/{evento_livre}", lambda c: {"location": "Sala 9"},
     (401, 403, 403, 200, 403, 200)),
    ("DELETE", "/eventos/{evento_livre}", None, (401, 403, 403, 204, 403, 204)),
    # -------------------------------------------------- inscrições
    ("POST", "/inscricoes", lambda c: {"user_id": c["aluno"], "event_id": c["evento_livre"]},
     (401, 201, 403, 201, 403, 201)),
    ("GET", "/inscricoes?event_id={evento}", None, (401, 200, 200, 200, 403, 200)),
    ("POST", "/inscricoes/{inscricao}/cancelar", None, (401, 200, 403, 200, 403, 200)),
    ("PATCH", "/inscricoes/{inscricao}/presenca", lambda c: {"attended": True},
     (401, 403, 403, 200, 403, 200)),
    ("DELETE", "/inscricoes/{inscricao}", None, (401, 403, 403, 204, 403, 204)),
    # Sem presença confirmada o certificado dá 400 (RN06). O importante aqui é
    # que quem não é dono/responsável recebe 403 ANTES de chegar na regra.
    ("GET", "/inscricoes/{inscricao}/certificado", None, (401, 400, 403, 400, 403, 400)),
    # -------------------------------------------------- relatórios
    ("GET", "/relatorios/resumo", None, (401, 403, 403, 403, 403, 200)),
]


def _casos():
    for metodo, rota, corpo, esperados in MATRIZ:
        assert len(esperados) == len(PERFIS), rota
        for perfil, status in zip(PERFIS, esperados):
            yield pytest.param(
                metodo, rota, corpo, perfil, status,
                id=f"{metodo} {rota} | {perfil} -> {status}",
            )


@pytest.fixture
def cenario(client, headers, usuarios, curso, evento, inscricao):
    """Ids que as rotas da matriz usam.

    - `evento` já tem a inscrição do aluno;
    - `evento_livre` não tem inscrição (dá para excluir sem cair na RC01).
    """
    evento_livre = novo_evento(client, headers, usuarios, curso, title="Evento livre")
    return {
        "aluno": usuarios["aluno"]["id"],
        "outro_aluno": usuarios["outro_aluno"]["id"],
        "curso": curso["id"],
        "evento": evento["id"],
        "evento_livre": evento_livre["id"],
        "inscricao": inscricao["id"],
        "futuro": evento["start_at"],
    }


@pytest.mark.parametrize("metodo, rota, corpo, perfil, esperado", list(_casos()))
def test_matriz(client, headers, usuarios, cenario, metodo, rota, corpo, perfil, esperado):
    url = API + rota.format(**cenario)
    dados = dict(cenario, eu=usuarios[perfil]["id"] if perfil != "anonimo" else 0)
    json = corpo(dados) if corpo else None

    resposta = client.request(metodo, url, headers=headers[perfil], json=json)

    assert resposta.status_code == esperado, (
        f"{metodo} {url} como {perfil}: esperado {esperado}, veio "
        f"{resposta.status_code} -> {resposta.text}"
    )
    if esperado == 401:
        assert resposta.headers.get("WWW-Authenticate") == "Bearer"


# ---------------------------------------------------------------------------
# A matriz do código tem que bater com o que foi definido na 1ª unidade.
# ---------------------------------------------------------------------------

MATRIZ_DEFINIDA = {
    "participante": {"view_public", "manage_own_registration"},
    "professor": {
        "view_public", "manage_own_registration", "view_users", "manage_events",
        "manage_own_events", "control_attendance", "manage_courses",
    },
    "admin": {permission.value for permission in Permission},
}


def test_matriz_do_codigo_e_a_mesma_do_documento():
    no_codigo = {
        perfil: {permission.value for permission in permissoes}
        for perfil, permissoes in ROLE_PERMISSIONS.items()
    }
    assert no_codigo == MATRIZ_DEFINIDA


def test_somente_admin_tem_relatorio_e_gestao_de_usuarios():
    for perfil, permissoes in ROLE_PERMISSIONS.items():
        for exclusiva in (Permission.VIEW_REPORTS, Permission.MANAGE_USERS):
            assert (exclusiva in permissoes) == (perfil == "admin"), (perfil, exclusiva)


@pytest.mark.parametrize("perfil, role", [
    ("aluno", "participante"), ("professor", "professor"), ("admin", "admin"),
])
def test_endpoint_permissoes_mostra_as_do_proprio_perfil(client, headers, perfil, role):
    resposta = client.get(f"{API}/auth/permissoes", headers=headers[perfil])
    assert resposta.status_code == 200
    assert resposta.json()["role"] == role
    assert set(resposta.json()["permissions"]) == MATRIZ_DEFINIDA[role]


def test_endpoint_matriz_e_publico(client, banco_limpo):
    resposta = client.get(f"{API}/auth/matriz")
    assert resposta.status_code == 200
    assert set(resposta.json()["perfis"]) == {"participante", "professor", "admin"}


def test_seed_grava_no_banco_a_mesma_matriz_do_codigo(banco_limpo):
    """O seed lê o access_control.py, então o banco e a API não divergem."""
    from api_certificados_coding.backend.app.database.seed import populate_database

    populate_database(force=True)
    connection = get_connection()
    try:
        linhas = connection.execute(
            """SELECT r.name AS perfil, p.code AS permissao
               FROM role_permissions rp
               JOIN roles r ON r.id = rp.role_id
               JOIN permissions p ON p.id = rp.permission_id"""
        ).fetchall()
    finally:
        connection.close()
    no_banco: dict[str, set[str]] = {}
    for linha in linhas:
        no_banco.setdefault(linha["perfil"], set()).add(linha["permissao"])
    assert no_banco == MATRIZ_DEFINIDA
