"""Acesso ao banco na tabela de usuários.

Os repositórios só sabem SQL: recebem a conexão, executam a consulta e devolvem
objetos do domínio. Nenhuma regra de negócio mora aqui.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any, Optional

from ..database.converters import to_iso
from ..models.entities import User

# Traz também o nome do curso em uma única consulta (evita N+1).
USER_SELECT = """
SELECT u.*, c.name AS course_name
FROM users u
LEFT JOIN courses c ON c.id = u.course_id
"""


def insert_user(
    connection: sqlite3.Connection,
    *,
    name: str,
    email: str,
    password_hash: str,
    role: str,
    department: str,
    course_id: Optional[int],
    created_at: datetime,
) -> int:
    """Insere o usuário e devolve o id gerado."""
    cursor = connection.execute(
        """
        INSERT INTO users(
            name, email, password_hash, role, department,
            course_id, is_active, created_at, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
        """,
        (
            name,
            email,
            password_hash,
            role,
            department,
            course_id,
            to_iso(created_at),
            to_iso(created_at),
        ),
    )
    return int(cursor.lastrowid)


def get_user_by_id(connection: sqlite3.Connection, user_id: int) -> Optional[User]:
    row = connection.execute(USER_SELECT + " WHERE u.id = ?", (user_id,)).fetchone()
    return User.from_row(row) if row else None


def get_user_by_email(connection: sqlite3.Connection, email: str) -> Optional[User]:
    """A coluna email é COLLATE NOCASE, então a comparação ignora maiúsculas."""
    row = connection.execute(
        USER_SELECT + " WHERE u.email = ?", (email.strip(),)
    ).fetchone()
    return User.from_row(row) if row else None


def list_users(
    connection: sqlite3.Connection,
    *,
    limit: int,
    offset: int,
    search: Optional[str] = None,
    role: Optional[str] = None,
    department: Optional[str] = None,
    course_id: Optional[int] = None,
    only_active: bool = True,
) -> list[User]:
    """Lista usuários com filtros opcionais para a área administrativa."""
    conditions: list[str] = []
    values: list[Any] = []
    if only_active:
        conditions.append("u.is_active = 1")
    if search:
        text = f"%{search.strip()}%"
        conditions.append("(u.name LIKE ? OR u.email LIKE ?)")
        values.extend([text, text])
    if role:
        conditions.append("u.role = ?")
        values.append(role)
    if department:
        conditions.append("u.department = ?")
        values.append(department.strip())
    if course_id is not None:
        conditions.append("u.course_id = ?")
        values.append(course_id)
    where = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    values.extend([limit, offset])
    rows = connection.execute(
        USER_SELECT
        + where
        + " ORDER BY u.name COLLATE NOCASE, u.id LIMIT ? OFFSET ?",
        values,
    ).fetchall()
    return [User.from_row(row) for row in rows]


def count_users(connection: sqlite3.Connection, *, only_active: bool = True) -> int:
    if only_active:
        return int(
            connection.execute(
                "SELECT COUNT(*) AS total FROM users WHERE is_active = 1"
            ).fetchone()["total"]
        )
    return int(
        connection.execute("SELECT COUNT(*) AS total FROM users").fetchone()["total"]
    )


def update_password(
    connection: sqlite3.Connection,
    user_id: int,
    password_hash: str,
    updated_at: datetime,
) -> None:
    """Atualiza apenas o hash da senha e a data de alteração."""
    connection.execute(
        """
        UPDATE users
        SET password_hash = ?, updated_at = ?
        WHERE id = ?
        """,
        (password_hash, to_iso(updated_at), user_id),
    )


def set_active(
    connection: sqlite3.Connection,
    user_id: int,
    is_active: bool,
    updated_at: datetime,
) -> None:
    """Ativa ou desativa o usuário (soft delete simples)."""
    connection.execute(
        """
        UPDATE users
        SET is_active = ?, updated_at = ?
        WHERE id = ?
        """,
        (1 if is_active else 0, to_iso(updated_at), user_id),
    )


# Só estes campos podem ser alterados pelo PATCH /usuarios/{id}. A lista fixa
# evita montar SQL com nome de coluna vindo do cliente.
UPDATABLE_FIELDS = ("name", "department", "course_id", "role")


def update_user_fields(
    connection: sqlite3.Connection,
    user_id: int,
    changes: dict[str, Any],
    updated_at: datetime,
) -> None:
    fields = [field for field in UPDATABLE_FIELDS if field in changes]
    if not fields:
        return
    assignments = ", ".join(f"{field} = ?" for field in fields)
    values = [changes[field] for field in fields]
    values.extend([to_iso(updated_at), user_id])
    connection.execute(
        f"UPDATE users SET {assignments}, updated_at = ? WHERE id = ?",
        values,
    )
