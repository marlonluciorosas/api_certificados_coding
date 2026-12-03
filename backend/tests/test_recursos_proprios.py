"""Testes de acesso aos PRÓPRIOS recursos.

A matriz diz o que cada perfil pode fazer de forma geral. Estes testes conferem
a parte mais fina: mesmo tendo a permissão, o usuário só mexe no que é dele.
"""
from __future__ import annotations

from .conftest import API


# ------------------------------------------------------------ participante

def test_participante_lista_somente_as_proprias_inscricoes(client, headers, usuarios, evento, inscricao):
    client.post(
        f"{API}/inscricoes",
        headers=headers["outro_aluno"],
        json={"user_id": usuarios["outro_aluno"]["id"], "event_id": evento["id"]},
    )
    resposta = client.get(f"{API}/inscricoes", headers=headers["aluno"])
    assert resposta.status_code == 200
    donos = {item["user_id"] for item in resposta.json()}
    assert donos == {usuarios["aluno"]["id"]}


def test_participante_nao_consulta_inscricoes_de_outro(client, headers, usuarios, inscricao):
    resposta = client.get(
        f"{API}/inscricoes",
        headers=headers["outro_aluno"],
        params={"user_id": usuarios["aluno"]["id"]},
    )
    assert resposta.status_code == 403


def test_participante_nao_inscreve_outra_pessoa(client, headers, usuarios, evento):
    resposta = client.post(
        f"{API}/inscricoes",
        headers=headers["aluno"],
        json={"user_id": usuarios["outro_aluno"]["id"], "event_id": evento["id"]},
    )
    assert resposta.status_code == 403


def test_participante_nao_cancela_inscricao_de_outro(client, headers, inscricao):
    resposta = client.post(
        f"{API}/inscricoes/{inscricao['id']}/cancelar", headers=headers["outro_aluno"]
    )
    assert resposta.status_code == 403
    # E a inscrição continua ativa.
    dono = client.get(f"{API}/inscricoes", headers=headers["aluno"]).json()
    assert dono[0]["status"] == "inscrita"


def test_participante_nao_emite_certificado_de_outro(client, headers, inscricao):
    client.patch(
        f"{API}/inscricoes/{inscricao['id']}/presenca",
        headers=headers["professor"],
        json={"attended": True},
    )
    alheio = client.get(f"{API}/inscricoes/{inscricao['id']}/certificado", headers=headers["outro_aluno"])
    proprio = client.get(f"{API}/inscricoes/{inscricao['id']}/certificado", headers=headers["aluno"])
    assert alheio.status_code == 403
    assert proprio.status_code == 200


def test_participante_edita_o_proprio_cadastro_mas_nao_o_de_outro(client, headers, usuarios):
    proprio = client.patch(
        f"{API}/usuarios/{usuarios['aluno']['id']}",
        headers=headers["aluno"],
        json={"name": "Aluno Renomeado"},
    )
    alheio = client.patch(
        f"{API}/usuarios/{usuarios['outro_aluno']['id']}",
        headers=headers["aluno"],
        json={"name": "Invasão"},
    )
    assert proprio.status_code == 200 and proprio.json()["name"] == "Aluno Renomeado"
    assert alheio.status_code == 403


def test_participante_nao_consegue_se_promover_a_admin(client, headers, usuarios):
    resposta = client.patch(
        f"{API}/usuarios/{usuarios['aluno']['id']}",
        headers=headers["aluno"],
        json={"role": "admin"},
    )
    assert resposta.status_code == 403
    me = client.get(f"{API}/auth/me", headers=headers["aluno"]).json()
    assert me["role"] == "participante"


def test_campo_extra_no_cadastro_e_recusado(client, headers, usuarios):
    """Tentar mandar algo como is_active pelo PATCH não passa (422)."""
    resposta = client.patch(
        f"{API}/usuarios/{usuarios['aluno']['id']}",
        headers=headers["aluno"],
        json={"is_active": False},
    )
    assert resposta.status_code == 422


def test_lista_de_usuarios_do_participante_so_tem_ele(client, headers, usuarios):
    resposta = client.get(f"{API}/usuarios", headers=headers["aluno"])
    assert resposta.status_code == 200
    assert [u["id"] for u in resposta.json()] == [usuarios["aluno"]["id"]]


# ------------------------------------------------------------ professor

def test_professor_nao_edita_evento_de_outro_professor(client, headers, evento_outro_professor):
    resposta = client.patch(
        f"{API}/eventos/{evento_outro_professor['id']}",
        headers=headers["professor"],
        json={"title": "Peguei o seu evento"},
    )
    assert resposta.status_code == 403


def test_professor_nao_marca_presenca_em_evento_alheio(client, headers, inscricao):
    resposta = client.patch(
        f"{API}/inscricoes/{inscricao['id']}/presenca",
        headers=headers["outro_professor"],
        json={"attended": True},
    )
    assert resposta.status_code == 403


def test_professor_so_ve_inscricoes_dos_proprios_eventos(
    client, headers, usuarios, evento, evento_outro_professor, inscricao
):
    client.post(
        f"{API}/inscricoes",
        headers=headers["outro_aluno"],
        json={"user_id": usuarios["outro_aluno"]["id"], "event_id": evento_outro_professor["id"]},
    )
    visiveis = client.get(f"{API}/inscricoes", headers=headers["professor"]).json()
    assert {item["event_id"] for item in visiveis} == {evento["id"]}

    # O admin vê as duas.
    todas = client.get(f"{API}/inscricoes", headers=headers["admin"]).json()
    assert len(todas) == 2


def test_professor_inscreve_aluno_so_no_proprio_evento(
    client, headers, usuarios, evento, evento_outro_professor
):
    aluno_id = usuarios["aluno"]["id"]
    no_meu = client.post(
        f"{API}/inscricoes", headers=headers["professor"],
        json={"user_id": aluno_id, "event_id": evento["id"]},
    )
    no_do_colega = client.post(
        f"{API}/inscricoes", headers=headers["professor"],
        json={"user_id": aluno_id, "event_id": evento_outro_professor["id"]},
    )
    assert no_meu.status_code == 201
    assert no_do_colega.status_code == 403


def test_professor_nao_edita_cadastro_de_aluno(client, headers, usuarios):
    resposta = client.patch(
        f"{API}/usuarios/{usuarios['aluno']['id']}",
        headers=headers["professor"],
        json={"department": "Outro"},
    )
    assert resposta.status_code == 403


# ------------------------------------------------------------ administrador

def test_admin_gerencia_evento_de_qualquer_professor(client, headers, evento_outro_professor):
    resposta = client.patch(
        f"{API}/eventos/{evento_outro_professor['id']}",
        headers=headers["admin"],
        json={"location": "Auditório Central"},
    )
    assert resposta.status_code == 200
    assert resposta.json()["location"] == "Auditório Central"
