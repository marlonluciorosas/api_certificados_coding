"""Regras de "dono do recurso", usadas por mais de um serviço.

A matriz de perfis (`access_control.py`) diz se o perfil pode fazer um tipo de
operação. Aqui fica a segunda parte da checagem: se aquele usuário pode mexer
naquele registro específico (RN03 e RN04).

Exemplo: professor tem a permissão `control_attendance`, mas só pode marcar
presença nos eventos em que ele é o responsável.
"""
from __future__ import annotations

import sqlite3

from ..models.entities import Event, Registration, User
from ..repositories import user_repository
from .errors import ForbiddenError, NotFoundError, RuleError


def get_actor(connection: sqlite3.Connection, actor_id: int) -> User:
    """Carrega quem está fazendo a requisição."""
    actor = user_repository.get_user_by_id(connection, actor_id)
    if actor is None:
        raise NotFoundError("Usuário autenticado não encontrado.")
    return actor


def is_admin_or_responsible(actor: User, event: Event) -> bool:
    """Administrador pode tudo; professor só no evento que ele coordena (RN03)."""
    return actor.is_admin or (actor.is_teacher and actor.id == event.responsible_id)


def require_event_manager(
    connection: sqlite3.Connection, actor_id: int, event: Event
) -> User:
    """Exige Administrador ou Professor responsável pelo evento."""
    actor = get_actor(connection, actor_id)
    if not is_admin_or_responsible(actor, event):
        raise ForbiddenError(
            "A operação exige perfil Administrador ou Professor responsável pelo evento."
        )
    return actor


def require_staff(connection: sqlite3.Connection, actor_id: int) -> User:
    """Exige perfil de equipe (Administrador ou Professor)."""
    actor = get_actor(connection, actor_id)
    if not actor.is_staff:
        raise ForbiddenError("Somente Administrador ou Professor pode fazer esta operação.")
    return actor


def require_managers_user(connection: sqlite3.Connection, user_id: int) -> User:
    """Garante que o responsável/coordenador informado existe e é da equipe."""
    responsible = user_repository.get_user_by_id(connection, user_id)
    if responsible is None:
        raise RuleError("O responsável informado não existe.")
    if not responsible.is_staff or not responsible.is_active:
        raise RuleError("O responsável pelo evento deve ser Administrador ou Professor ativo.")
    return responsible


def can_register_for(actor: User, target_user_id: int, event: Event) -> bool:
    """Quem pode inscrever alguém num evento (RN04).

    - qualquer um pode se inscrever;
    - admin pode inscrever qualquer pessoa;
    - professor só inscreve outras pessoas nos eventos que ele é responsável.

    Antes o professor podia inscrever qualquer aluno em qualquer evento, o que
    não fazia sentido com a ideia de "cada um cuida do que é seu".
    """
    if actor.id == target_user_id:
        return True
    return is_admin_or_responsible(actor, event)


def can_manage_registration(actor: User, registration: Registration) -> bool:
    """Dono da inscrição, admin ou professor responsável pelo evento."""
    if actor.id == registration.user_id or actor.is_admin:
        return True
    return actor.is_teacher and actor.id == registration.event_responsible_id

