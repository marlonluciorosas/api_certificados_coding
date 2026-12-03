"""Testes pedidos na 2ª entrega.

A classe base reaproveita o cenário simples da API, mas os testes abaixo ficam
na pasta tests/ para facilitar a apresentação com `pytest -v`.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .base import ApiTestCase


class TestEntrega2(ApiTestCase):
    def test_rota_protegida_sem_token_retorna_401(self) -> None:
        resposta = self.client.get("/api/v1/auth/me")
        self.assertEqual(resposta.status_code, 401)
        self.assertIn("WWW-Authenticate", resposta.headers)

    def test_login_com_senha_errada_retorna_401(self) -> None:
        resposta = self.client.post(
            "/api/v1/auth/login",
            json={"email": "alice@faculdade.edu", "password": "senha-errada"},
        )
        self.assertEqual(resposta.status_code, 401)

    def test_participante_nao_pode_criar_professor(self) -> None:
        resposta = self.client.post(
            "/api/v1/usuarios",
            headers=self.login("alice@faculdade.edu", "aluno123"),
            json={
                "name": "Professor Indevido",
                "email": "indevido@faculdade.edu",
                "password": "senha123",
                "role": "professor",
            },
        )
        self.assertEqual(resposta.status_code, 403)

    def test_cadastro_publico_nao_pode_criar_admin(self) -> None:
        resposta = self.client.post(
            "/api/v1/usuarios",
            json={
                "name": "Admin Indevido",
                "email": "admin.indevido@faculdade.edu",
                "password": "senha123",
                "role": "admin",
            },
        )
        self.assertEqual(resposta.status_code, 401)

    def test_participante_so_enxerga_o_proprio_usuario(self) -> None:
        resposta = self.client.get(
            f"/api/v1/usuarios/{self.bob['id']}",
            headers=self.login("alice@faculdade.edu", "aluno123"),
        )
        self.assertEqual(resposta.status_code, 403)

    def test_participante_nao_cadastra_curso(self) -> None:
        resposta = self.client.post(
            "/api/v1/cursos",
            headers=self.login("alice@faculdade.edu", "aluno123"),
            json={"name": "Engenharia de Dados", "code": "ED"},
        )
        self.assertEqual(resposta.status_code, 403)

    def test_professor_pode_cadastrar_evento(self) -> None:
        resposta = self.client.post(
            "/api/v1/eventos",
            headers=self.login("prof@faculdade.edu"),
            json={
                "title": "Palestra de APIs",
                "description": "Atividade de teste.",
                "start_at": (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
                "location": "Sala 2",
                "capacity": 20,
                "duration_hours": 2,
                "responsible_id": self.professor["id"],
                "course_id": self.curso["id"],
            },
        )
        self.assertEqual(resposta.status_code, 201, resposta.text)

    def test_participante_nao_pode_marcar_presenca(self) -> None:
        evento = self.create_event()
        inscricao = self.register(evento, self.alice)
        resposta = self.client.patch(
            f"/api/v1/inscricoes/{inscricao['id']}/presenca",
            headers=self.login("alice@faculdade.edu", "aluno123"),
            json={"attended": True},
        )
        self.assertEqual(resposta.status_code, 403)

    def test_relatorio_e_restrito_ao_administrador(self) -> None:
        resposta = self.client.get(
            "/api/v1/relatorios/resumo",
            headers=self.login("prof@faculdade.edu"),
        )
        self.assertEqual(resposta.status_code, 403)
        permitido = self.client.get(
            "/api/v1/relatorios/resumo",
            headers=self.login("admin@faculdade.edu"),
        )
        self.assertEqual(permitido.status_code, 200)

    def test_token_adulterado_continua_sendo_401(self) -> None:
        resposta = self.client.get(
            "/api/v1/auth/me",
            headers={"Authorization": "Bearer token.invalido"},
        )
        self.assertEqual(resposta.status_code, 401)
