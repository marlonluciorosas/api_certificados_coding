"""Conexão com o banco SQLite.

Responsabilidades desta camada:
- abrir a conexão com as configurações certas (chaves estrangeiras ligadas);
- oferecer o bloco `transaction()`, que faz commit no final e rollback se der erro;
- criar as tabelas (`init_db`) e limpar os dados quando for preciso (`clear_database`).
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterator

from ..core.config import settings
from .schema import SCHEMA_SQL

# Ordem usada para limpar as tabelas sem quebrar as chaves estrangeiras.
TABLES_IN_ORDER = (
    "event_tag_links",
    "attendance_records",
    "registration_history",
    "certificates",
    "event_speakers",
    "event_sessions",
    "waitlist_entries",
    "event_feedback",
    "notifications",
    "course_prerequisites",
    "revoked_tokens",
    "registrations",
    "events",
    "venues",
    "event_tags",
    "event_categories",
    "campuses",
    "courses",
    "users",
    "academic_departments",
    "role_permissions",
    "permissions",
    "roles",
    "audit_logs",
    "login_attempts",
)


def get_connection() -> sqlite3.Connection:
    """Abre uma conexão nova, já configurada para a API."""
    settings.database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(
        settings.database_path,
        timeout=10,
        isolation_level=None,  # controlamos as transações na mão
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    # WAL melhora leituras concorrentes (várias consultas enquanto grava).
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    return connection


@contextmanager
def transaction(immediate: bool = False) -> Iterator[sqlite3.Connection]:
    """Executa um bloco dentro de uma transação.

    Usamos BEGIN IMMEDIATE nas operações que contam registros antes de gravar
    (inscrição, cancelamento, presença). Assim dois pedidos simultâneos não
    conseguem passar pela mesma verificação de vagas.
    """
    connection = get_connection()
    try:
        connection.execute("BEGIN IMMEDIATE" if immediate else "BEGIN")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _ensure_column(
    connection: sqlite3.Connection,
    table: str,
    column: str,
    definition: str,
) -> None:
    """Adiciona coluna se ela ainda não existir (migração leve)."""
    columns = {
        row["name"] for row in connection.execute(f"PRAGMA table_info({table})")
    }
    if column not in columns:
        connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def init_db() -> None:
    """Cria as tabelas e os índices sem apagar dados existentes.

    Também aplica pequenas migrações (colunas novas) de forma segura.
    """
    connection = get_connection()
    try:
        connection.executescript(SCHEMA_SQL)
        # Migrações leves para bases já criadas em versões anteriores.
        _ensure_column(
            connection, "users", "department", "TEXT NOT NULL DEFAULT 'Acadêmico'"
        )
        _ensure_column(
            connection, "users", "is_active", "INTEGER NOT NULL DEFAULT 1"
        )
        _ensure_column(connection, "users", "updated_at", "TEXT")
        _ensure_column(connection, "users", "department_id", "INTEGER")
        _ensure_column(connection, "courses", "department_id", "INTEGER")
        _ensure_column(connection, "events", "category_id", "INTEGER")
        _ensure_column(connection, "events", "venue_id", "INTEGER")
        _ensure_column(
            connection, "events", "status", "TEXT NOT NULL DEFAULT 'publicado'"
        )
        _ensure_column(connection, "events", "registration_deadline", "TEXT")
        # Índice que depende da coluna is_active (criado só depois da migração).
        connection.execute(
            "CREATE INDEX IF NOT EXISTS idx_users_role_active "
            "ON users(role, is_active)"
        )
    finally:
        connection.close()


def clear_database() -> None:
    """Apaga todos os registros (usado pelo popular_banco.py --recriar)."""
    with transaction() as connection:
        for table in TABLES_IN_ORDER:
            connection.execute(f"DELETE FROM {table}")
        connection.execute(
            "DELETE FROM sqlite_sequence WHERE name IN "
            "('event_tag_links', 'attendance_records', 'registration_history', "
            "'certificates', 'event_speakers', 'event_sessions', 'waitlist_entries', "
            "'event_feedback', 'notifications', 'course_prerequisites', "
            "'revoked_tokens', 'registrations', 'events', 'venues', 'event_tags', "
            "'event_categories', 'campuses', 'courses', 'users', 'academic_departments', "
            "'role_permissions', 'permissions', 'roles', 'audit_logs', 'login_attempts')"
        )


def database_is_empty() -> bool:
    """Diz se ainda não existe nenhum usuário cadastrado."""
    connection = get_connection()
    try:
        total = connection.execute(
            "SELECT COUNT(*) AS total FROM users"
        ).fetchone()["total"]
        return int(total) == 0
    finally:
        connection.close()
