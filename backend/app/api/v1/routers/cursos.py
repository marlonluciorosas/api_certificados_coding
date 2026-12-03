"""Rotas de cursos.

Consulta é pública; cadastro exige a permissão `manage_courses`
(Professor ou Administrador).
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from ....core.config import settings
from ....core.deps import require_permission
from ....models.entities import User
from ....schemas.course import CourseCreate, CourseRead
from ....services import course_service
from ....services.access_control import Permission

router = APIRouter(prefix="/cursos", tags=["Cursos"])


@router.post(
    "",
    response_model=CourseRead,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um curso (Administrador ou Professor)",
)
def cadastrar_curso(
    payload: CourseCreate,
    actor: User = Depends(require_permission(Permission.MANAGE_COURSES)),
) -> CourseRead:
    return course_service.create_course(
        actor_id=actor.id,
        name=payload.name,
        code=payload.code,
        coordinator_id=payload.coordinator_id,
    )


@router.get("", response_model=list[CourseRead], summary="Lista os cursos")
def consultar_cursos(
    limit: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size),
    offset: int = Query(default=0, ge=0),
) -> list[CourseRead]:
    """Consulta aberta: a lista de cursos é informação pública do evento."""
    return course_service.list_courses(limit=limit, offset=offset)


@router.get("/{course_id}", response_model=CourseRead, summary="Consulta um curso")
def consultar_curso(course_id: int) -> CourseRead:
    return course_service.get_course(course_id)
