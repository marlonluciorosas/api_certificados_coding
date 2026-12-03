"""Routers da versão 1 da API (um arquivo por assunto)."""

from .......backend.app.api.v1.routers import auth, cursos, dashboard, eventos, info, inscricoes, usuarios

__all__ = ["auth", "cursos", "dashboard", "eventos", "info", "inscricoes", "usuarios"]
