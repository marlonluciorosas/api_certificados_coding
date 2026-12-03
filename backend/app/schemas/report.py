"""Respostas dos relatórios administrativos da aplicação."""
from __future__ import annotations

from pydantic import BaseModel, Field


class SystemSummaryRead(BaseModel):
    """Indicadores rápidos para acompanhar a ocupação do sistema."""

    generated_at: str
    total_usuarios: int
    total_cursos: int
    total_eventos: int
    eventos_futuros: int
    eventos_finalizados: int
    total_inscricoes: int
    inscricoes_ativas: int
    inscricoes_canceladas: int
    presencas_confirmadas: int
    usuarios_por_perfil: dict[str, int] = Field(default_factory=dict)
    eventos_por_curso: dict[str, int] = Field(default_factory=dict)
