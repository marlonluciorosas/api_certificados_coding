"""Matriz de permissões da aplicação (RBAC).

Na primeira entrega a matriz existia só no documento. Agora ela está aqui e é
usada de verdade pelas rotas, através da dependência `require_permission` do
arquivo `app/core/deps.py`. O seed do banco também lê este arquivo para gravar
as tabelas `roles`, `permissions` e `role_permissions`, então existe uma fonte
única: mudou aqui, muda no código e no banco.

Divisão de responsabilidades:
- este módulo responde "o PERFIL pode fazer esse tipo de operação?";
- os services respondem "esse USUÁRIO pode mexer NESSE recurso?" (dono da
  inscrição, professor responsável pelo evento etc.).
"""
from __future__ import annotations

from enum import Enum

from ..models.entities import User, UserRole
from .errors import ForbiddenError


class Permission(str, Enum):
    VIEW_PUBLIC = "view_public"
    MANAGE_OWN_REGISTRATION = "manage_own_registration"
    VIEW_USERS = "view_users"
    MANAGE_EVENTS = "manage_events"
    MANAGE_OWN_EVENTS = "manage_own_events"
    CONTROL_ATTENDANCE = "control_attendance"
    MANAGE_COURSES = "manage_courses"
    MANAGE_USERS = "manage_users"
    VIEW_REPORTS = "view_reports"


# Texto usado no Swagger, no seed e na documentação.
PERMISSION_DESCRIPTIONS: dict[Permission, str] = {
    Permission.VIEW_PUBLIC: "Consultar cursos e eventos",
    Permission.MANAGE_OWN_REGISTRATION: "Fazer, consultar e cancelar as próprias inscrições",
    Permission.VIEW_USERS: "Consultar cadastro de outros usuários",
    Permission.MANAGE_EVENTS: "Cadastrar eventos",
    Permission.MANAGE_OWN_EVENTS: "Editar e excluir eventos sob sua responsabilidade",
    Permission.CONTROL_ATTENDANCE: "Confirmar presença nos eventos sob sua responsabilidade",
    Permission.MANAGE_COURSES: "Cadastrar cursos",
    Permission.MANAGE_USERS: "Criar perfis elevados, alterar perfil e desativar contas",
    Permission.VIEW_REPORTS: "Consultar o relatório geral do sistema",
}

ROLE_PERMISSIONS: dict[str, frozenset[Permission]] = {
    UserRole.PARTICIPANTE.value: frozenset({
        Permission.VIEW_PUBLIC,
        Permission.MANAGE_OWN_REGISTRATION,
    }),
    UserRole.PROFESSOR.value: frozenset({
        Permission.VIEW_PUBLIC,
        Permission.MANAGE_OWN_REGISTRATION,
        Permission.VIEW_USERS,
        Permission.MANAGE_EVENTS,
        Permission.MANAGE_OWN_EVENTS,
        Permission.CONTROL_ATTENDANCE,
        Permission.MANAGE_COURSES,
    }),
    # O administrador recebe todas as permissões que existirem no Enum.
    UserRole.ADMIN.value: frozenset(Permission),
}


def has_permission(user: User, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(user.role, frozenset())


def require_permission(user: User, permission: Permission) -> User:
    """Versão para usar dentro dos services (a das rotas fica no deps.py)."""
    if not has_permission(user, permission):
        raise ForbiddenError(
            f"O perfil '{user.role}' não possui a permissão '{permission.value}'."
        )
    return user


def permissions_for(role: str) -> list[str]:
    return sorted(permission.value for permission in ROLE_PERMISSIONS.get(role, ()))


def matrix_as_dict() -> dict[str, object]:
    """Matriz em formato JSON, usada no endpoint GET /api/v1/auth/matriz."""
    return {
        "perfis": {role: permissions_for(role) for role in ROLE_PERMISSIONS},
        "permissoes": {
            permission.value: PERMISSION_DESCRIPTIONS[permission] for permission in Permission
        },
    }
