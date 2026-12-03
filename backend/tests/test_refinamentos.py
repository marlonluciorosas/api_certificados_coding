"""Testes das funcionalidades acrescentadas no refinamento da aplicação."""
from __future__ import annotations

from .base import ApiTestCase


class RefinamentoTests(ApiTestCase):
    def test_lista_de_usuarios_aceita_filtros(self) -> None:
        resposta = self.client.get(
            "/api/v1/usuarios",
            headers=self.login("admin@faculdade.edu"),
            params={"busca": "Alice", "role": "participante"},
        )
        self.assertEqual(resposta.status_code, 200, resposta.text)
        usuarios = resposta.json()
        self.assertEqual(len(usuarios), 1)
        self.assertEqual(usuarios[0]["email"], "alice@faculdade.edu")

    def test_relatorio_geral_fica_restrito_ao_administrador(self) -> None:
        proibido = self.client.get(
            "/api/v1/relatorios/resumo",
            headers=self.login("alice@faculdade.edu", "aluno123"),
        )
        self.assertEqual(proibido.status_code, 403, proibido.text)

        permitido = self.client.get(
            "/api/v1/relatorios/resumo",
            headers=self.login("admin@faculdade.edu"),
        )
        self.assertEqual(permitido.status_code, 200, permitido.text)
        resumo = permitido.json()
        self.assertEqual(resumo["total_usuarios"], 5)
        self.assertEqual(resumo["total_cursos"], 1)
        self.assertIn("participante", resumo["usuarios_por_perfil"])
        self.assertIn("ADS", resumo["eventos_por_curso"])
