"""Relatórios de acompanhamento da secretaria acadêmica."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from ....core.deps import require_permission
from ....models.entities import User
from ....schemas.report import SystemSummaryRead
from ....services import report_service
from ....services.access_control import Permission

router = APIRouter(prefix="/relatorios", tags=["Relatórios"])


@router.get(
    "/resumo",
    response_model=SystemSummaryRead,
    summary="Consulta os indicadores gerais do banco",
)
def consultar_resumo(
    actor: User = Depends(require_permission(Permission.VIEW_REPORTS)),
) -> SystemSummaryRead:
    """Disponível ao administrador para acompanhamento da operação."""
    return report_service.get_system_summary(actor.id)
