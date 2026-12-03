"""Rotas de usuários.

Controle de acesso aplicado aqui:
- POST   /usuarios               público para participante; professor/admin só com admin logado
- GET    /usuarios               participante vê só ele mesmo; professor/admin veem a lista
- GET    /usuarios/{id}          participante só o próprio id (senão 403)
- PATCH  /usuarios/{id}          dono ou admin; trocar o perfil (role) só admin
- DELETE /usuarios/{id}          admin (desativa a conta, não apaga do banco)
- PATCH  /usuarios/{id}/reativar admin
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from ....core.config import settings
from ....core.deps import get_current_user, get_optional_current_user, require_permission
from ....models.entities import User, UserRole
from ....schemas.user import UserCreate, UserRead, UserUpdate
from ....services import user_service
from ....services.access_control import Permission, has_permission

router = APIRouter(prefix="/usuarios", tags=["Usuários"])


@router.post(
    "",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastra um usuário",
    responses={
        401: {"description": "Tentou criar professor/admin sem estar logado"},
        403: {"description": "Logado, mas sem permissão para criar professor/admin"},
    },
)
def cadastrar_usuario(
    payload: UserCreate,
    current_user: User | None = Depends(get_optional_current_user),
) -> UserRead:
    """Cadastra participante publicamente; perfis elevados exigem admin."""
    if payload.role != UserRole.PARTICIPANTE:
        if current_user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Faça login como administrador para criar este perfil.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not has_permission(current_user, Permission.MANAGE_USERS):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Somente administradores podem criar professores ou admins.",
            )
    return user_service.create_user(
        name=payload.name,
        email=payload.email,
        password=payload.password,
        role=payload.role.value,
        department=payload.department,
        course_id=payload.course_id,
    )


@router.get("", response_model=list[UserRead], summary="Lista usuários (paginado)")
def consultar_usuarios(
    limit: int = Query(default=settings.default_page_size, ge=1, le=settings.max_page_size),
    offset: int = Query(default=0, ge=0),
    busca: str | None = Query(default=None, min_length=2, max_length=80),
    role: UserRole | None = Query(default=None),
    department: str | None = Query(default=None, min_length=2, max_length=100),
    course_id: int | None = Query(default=None, gt=0),
    incluir_inativos: bool = Query(
        default=False, description="Somente admin: mostra também contas desativadas"
    ),
    actor: User = Depends(get_current_user),
) -> list[UserRead]:
    """Lista usuários; participante enxerga somente o próprio cadastro."""
    if not has_permission(actor, Permission.VIEW_USERS):
        # Em vez de 403, o participante recebe a lista "filtrada" com ele mesmo.
        # Assim o mesmo endpoint serve para todos os perfis.
        if role and role.value != actor.role:
            return []
        if busca and busca.lower() not in f"{actor.name} {actor.email}".lower():
            return []
        return [actor]
    return user_service.list_users(
        limit=limit,
        offset=offset,
        search=busca,
        role=role.value if role else None,
        department=department,
        course_id=course_id,
        only_active=not (incluir_inativos and actor.is_admin),
    )


@router.get("/{user_id}", response_model=UserRead, summary="Consulta um usuário")
def consultar_usuario(user_id: int, actor: User = Depends(get_current_user)) -> UserRead:
    if actor.id != user_id and not has_permission(actor, Permission.VIEW_USERS):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Participante só pode consultar o próprio usuário.",
        )
    return user_service.get_user(user_id)


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    summary="Edita o cadastro (dono ou Administrador)",
)
def editar_usuario(
    user_id: int,
    payload: UserUpdate,
    actor: User = Depends(get_current_user),
) -> UserRead:
    changes = payload.model_dump(exclude_unset=True)
    if "role" in changes and changes["role"] is not None:
        changes["role"] = changes["role"].value
    return user_service.update_user(actor=actor, target_id=user_id, changes=changes)


@router.delete(
    "/{user_id}",
    response_model=UserRead,
    summary="Desativa um usuário (Administrador)",
)
def desativar_usuario(
    user_id: int,
    actor: User = Depends(require_permission(Permission.MANAGE_USERS)),
) -> UserRead:
    """Soft delete: a conta fica com is_active = 0 e o token dela para de valer."""
    return user_service.deactivate_user(actor=actor, target_id=user_id)


@router.patch(
    "/{user_id}/reativar",
    response_model=UserRead,
    summary="Reativa um usuário desativado (Administrador)",
)
def reativar_usuario(
    user_id: int,
    actor: User = Depends(require_permission(Permission.MANAGE_USERS)),
) -> UserRead:
    return user_service.reactivate_user(actor=actor, target_id=user_id)
