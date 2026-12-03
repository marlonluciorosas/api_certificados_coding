"""Testes de FUNCIONALIDADE da API (fluxos completos e gestão de usuários)."""
from __future__ import annotations

from .conftest import API, novo_evento


def test_fluxo_completo_do_evento_ate_o_certificado(client, headers, usuarios, curso):
    # 1. professor cria o evento
    evento = novo_evento(client, headers, usuarios, curso, title="Hackathon", duration_hours=8)
    assert evento["available_spots"] == 10

    # 2. aluno se inscreve
    inscricao = client.post(
        f"{API}/inscricoes",
        headers=headers["aluno"],
        json={"user_id": usuarios["aluno"]["id"], "event_id": evento["id"]},
    )
    assert inscricao.status_code == 201
    inscricao_id = inscricao.json()["id"]

    # 3. ainda sem presença, não sai certificado (RN06)
    antes = client.get(f"{API}/inscricoes/{inscricao_id}/certificado", headers=headers["aluno"])
    assert antes.status_code == 400

    # 4. professor confirma a presença
    presenca = client.patch(
        f"{API}/inscricoes/{inscricao_id}/presenca",
        headers=headers["professor"],
        json={"attended": True},
    )
    assert presenca.status_code == 200 and presenca.json()["attended"] is True

    # 5. aluno emite o certificado
    certificado = client.get(f"{API}/inscricoes/{inscricao_id}/certificado", headers=headers["aluno"])
    assert certificado.status_code == 200
    assert certificado.json()["workload_hours"] == 8
    assert certificado.json()["certificate_id"].startswith("CERT-")

    # 6. o painel do aluno mostra o certificado disponível
    painel = client.get(f"{API}/dashboard", headers=headers["aluno"]).json()
    assert painel["inscricoes_ativas"] == 1
    assert painel["certificados_disponiveis"] == 1


def test_vagas_diminuem_e_evento_lotado_recusa_inscricao(client, headers, usuarios, curso):
    evento = novo_evento(client, headers, usuarios, curso, capacidade=1)
    primeira = client.post(
        f"{API}/inscricoes", headers=headers["aluno"],
        json={"user_id": usuarios["aluno"]["id"], "event_id": evento["id"]},
    )
    segunda = client.post(
        f"{API}/inscricoes", headers=headers["outro_aluno"],
        json={"user_id": usuarios["outro_aluno"]["id"], "event_id": evento["id"]},
    )
    assert primeira.status_code == 201
    assert segunda.status_code == 409
    assert client.get(f"{API}/eventos/{evento['id']}").json()["available_spots"] == 0


def test_cancelamento_libera_a_vaga(client, headers, usuarios, evento, inscricao):
    cancelar = client.post(f"{API}/inscricoes/{inscricao['id']}/cancelar", headers=headers["aluno"])
    assert cancelar.status_code == 200
    assert cancelar.json()["status"] == "cancelada"
    assert client.get(f"{API}/eventos/{evento['id']}").json()["available_spots"] == 10


def test_admin_desativa_e_reativa_usuario(client, headers, usuarios, login):
    aluno_id = usuarios["aluno"]["id"]
    desativado = client.delete(f"{API}/usuarios/{aluno_id}", headers=headers["admin"])
    assert desativado.status_code == 200 and desativado.json()["is_active"] is False

    # Some da listagem normal, mas aparece com incluir_inativos.
    ativos = client.get(f"{API}/usuarios", headers=headers["admin"]).json()
    todos = client.get(
        f"{API}/usuarios", headers=headers["admin"], params={"incluir_inativos": True}
    ).json()
    assert aluno_id not in {u["id"] for u in ativos}
    assert aluno_id in {u["id"] for u in todos}

    reativado = client.patch(f"{API}/usuarios/{aluno_id}/reativar", headers=headers["admin"])
    assert reativado.status_code == 200 and reativado.json()["is_active"] is True
    assert login("aluno@teste.edu")  # consegue logar de novo


def test_admin_nao_desativa_a_propria_conta(client, headers, usuarios):
    resposta = client.delete(f"{API}/usuarios/{usuarios['admin']['id']}", headers=headers["admin"])
    assert resposta.status_code == 400


def test_admin_promove_participante_a_professor(client, headers, usuarios):
    aluno_id = usuarios["aluno"]["id"]
    resposta = client.patch(
        f"{API}/usuarios/{aluno_id}", headers=headers["admin"], json={"role": "professor"}
    )
    assert resposta.status_code == 200 and resposta.json()["role"] == "professor"
    # Como o perfil é lido do banco a cada requisição, o token antigo já
    # passa a ter as permissões novas.
    permissoes = client.get(f"{API}/auth/permissoes", headers=headers["aluno"]).json()
    assert "manage_events" in permissoes["permissions"]


def test_admin_nao_tira_o_proprio_perfil_de_admin(client, headers, usuarios):
    resposta = client.patch(
        f"{API}/usuarios/{usuarios['admin']['id']}",
        headers=headers["admin"],
        json={"role": "participante"},
    )
    assert resposta.status_code == 400


def test_busca_de_eventos_e_publica(client, evento):
    resposta = client.get(f"{API}/eventos", params={"busca": "Tecnologia", "futuros": True})
    assert resposta.status_code == 200
    assert [e["id"] for e in resposta.json()] == [evento["id"]]
