"""Regras de negócio dos usuários (RN08 e regras de senha)."""
from __future__ import annotations

import sqlite3
from typing import Any, Optional

from ..core.config import settings
from ..core.security import hash_password, verify_password
from ..database.converters import now_utc
from ..database.session import get_connection, transaction
from ..models.entities import User
from ..repositories import course_repository, user_repository
from .errors import ConflictError, ForbiddenError, NotFoundError, RuleError


def validate_password(password: str) -> None:
    """Confere o tamanho e a mistura de letras e números da senha (RS03)."""
    if len(password) < settings.password_min_length:
        raise RuleError(
            f"A senha deve ter no mínimo {settings.password_min_length} caracteres."
        )
    if not any(char.isalpha() for char in password):
        raise RuleError("A senha deve conter pelo menos uma letra.")
    if not any(char.isdigit() for char in password):
        raise RuleError("A senha deve conter pelo menos um número.")


def get_user(user_id: int) -> User:
    connection = get_connection()
    try:
        user = user_repository.get_user_by_id(connection, user_id)
        if user is None:
            raise NotFoundError("Usuário não encontrado.")
        return user
    finally:
        connection.close()


def list_users(
    *,
    limit: int,
    offset: int = 0,
    search: Optional[str] = None,
    role: Optional[str] = None,
    department: Optional[str] = None,
    course_id: Optional[int] = None,
    only_active: bool = True,
) -> list[User]:
    connection = get_connection()
    try:
        return user_repository.list_users(
            connection,
            limit=limit,
            offset=offset,
            search=search,
            role=role,
            department=department,
            course_id=course_id,
            only_active=only_active,
        )
    finally:
        connection.close()


def count_users() -> int:
    connection = get_connection()
    try:
        return user_repository.count_users(connection, only_active=True)
    finally:
        connection.close()


def create_user(
    *,
    name: str,
    email: str,
    password: str,
    role: str,
    department: str = "Acadêmico",
    course_id: Optional[int] = None,
) -> User:
    """Cadastra o usuário guardando apenas o hash da senha."""
    validate_password(password)
    email = email.strip().lower()
    department = department.strip() or "Acadêmico"

    try:
        with transaction() as connection:
            if course_id is not None and course_repository.get_course_by_id(
                connection, course_id
            ) is None:
                raise RuleError("O curso informado não existe.")

            # RN08: e-mail é único. A checagem é antecipada, mas a restrição
            # UNIQUE da tabela continua valendo como garantia final.
            if user_repository.get_user_by_email(connection, email) is not None:
                raise ConflictError("Já existe um usuário cadastrado com este e-mail.")

            user_id = user_repository.insert_user(
                connection,
                name=name,
                email=email,
                password_hash=hash_password(password),
                role=role,
                department=department,
                course_id=course_id,
                created_at=now_utc(),
            )
            return user_repository.get_user_by_id(connection, user_id)  # type: ignore[return-value]
    except sqlite3.IntegrityError as error:
        raise ConflictError("Já existe um usuário cadastrado com este e-mail.") from error


def change_password(
    *,
    user_id: int,
    current_password: str,
    new_password: str,
) -> None:
    """Troca a senha do próprio usuário (exige a senha atual)."""
    validate_password(new_password)
    with transaction() as connection:
        user = user_repository.get_user_by_id(connection, user_id)
        if user is None or not user.is_active:
            raise NotFoundError("Usuário não encontrado.")
        if not verify_password(current_password, user.password_hash):
            # 400 e não 401: o usuário ESTÁ autenticado (o token é válido),
            # só errou um campo do formulário. Responder 401 aqui faria o
            # front-end achar que a sessão caiu.
            raise RuleError("Senha atual incorreta.")
        if verify_password(new_password, user.password_hash):
            raise RuleError("A nova senha deve ser diferente da senha atual.")
        user_repository.update_password(
            connection,
            user_id,
            hash_password(new_password),
            now_utc(),
        )


def update_user(*, actor: User, target_id: int, changes: dict[str, Any]) -> User:
    """Edita o cadastro (dono ou admin). Só o admin pode trocar o perfil.

    Regras:
    - participante/professor editam apenas o próprio cadastro;
    - mudar o campo `role` exige ser administrador (evita autoelevação);
    - o admin não pode tirar o próprio perfil de admin (para não ficar sem
      ninguém com acesso de administração por engano).
    """
    if actor.id != target_id and not actor.is_admin:
        raise ForbiddenError("Você só pode editar o próprio cadastro.")
    if "role" in changes and not actor.is_admin:
        raise ForbiddenError("Somente administradores podem alterar o perfil de um usuário.")
    if any(value is None for key, value in changes.items() if key != "course_id"):
        raise RuleError("Os campos enviados não podem receber valor nulo.")

    with transaction() as connection:
        target = user_repository.get_user_by_id(connection, target_id)
        if target is None:
            raise NotFoundError("Usuário não encontrado.")
        if "role" in changes and actor.id == target_id and changes["role"] != target.role:
            raise RuleError("O administrador não pode alterar o próprio perfil.")
        if changes.get("course_id") is not None and course_repository.get_course_by_id(
            connection, changes["course_id"]
        ) is None:
            raise RuleError("O curso informado não existe.")
        if "department" in changes:
            changes["department"] = changes["department"].strip() or "Acadêmico"
        user_repository.update_user_fields(connection, target_id, changes, now_utc())
        updated = user_repository.get_user_by_id(connection, target_id)
        assert updated is not None
        return updated


def deactivate_user(*, actor: User, target_id: int) -> User:
    """Desativa um usuário (apenas admin). Soft delete."""
    if not actor.is_admin:
        raise ForbiddenError("Apenas administradores podem desativar usuários.")
    if actor.id == target_id:
        raise RuleError("Não é possível desativar a própria conta.")
    with transaction() as connection:
        target = user_repository.get_user_by_id(connection, target_id)
        if target is None:
            raise NotFoundError("Usuário não encontrado.")
        if not target.is_active:
            raise RuleError("Usuário já está desativado.")
        user_repository.set_active(connection, target_id, False, now_utc())
        updated = user_repository.get_user_by_id(connection, target_id)
        assert updated is not None
        return updated


def reactivate_user(*, actor: User, target_id: int) -> User:
    """Reativa uma conta desativada (apenas admin)."""
    if not actor.is_admin:
        raise ForbiddenError("Apenas administradores podem reativar usuários.")
    with transaction() as connection:
        target = user_repository.get_user_by_id(connection, target_id)
        if target is None:
            raise NotFoundError("Usuário não encontrado.")
        if target.is_active:
            raise RuleError("Usuário já está ativo.")
        user_repository.set_active(connection, target_id, True, now_utc())
        updated = user_repository.get_user_by_id(connection, target_id)
        assert updated is not None
        return updated
