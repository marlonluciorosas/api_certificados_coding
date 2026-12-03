"""Recursos de segurança persistidos no SQLite.

A ideia é manter a solução simples para um projeto acadêmico, mas com práticas
que fariam diferença em uma aplicação real: auditoria e revogação explícita de
JWTs. Nenhuma senha ou token completo é salvo, apenas o jti (identificador).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from typing import Any, Optional

from ..database.converters import to_iso


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def is_token_revoked(connection: sqlite3.Connection, jti: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM revoked_tokens WHERE jti = ? LIMIT 1", (jti,)
    ).fetchone()
    return row is not None


def revoke_token(jti: str, user_id: int, expires_at: int, reason: str = "logout") -> None:
    """Revoga um token sem guardar seu conteúdo sensível."""
    with _transaction() as connection:
        connection.execute(
            """INSERT OR IGNORE INTO revoked_tokens
               (jti, user_id, expires_at, revoked_at, reason)
               VALUES (?, ?, ?, ?, ?)""",
            (jti, user_id, expires_at, to_iso(utc_now()), reason),
        )


def audit(
    action: str,
    *,
    user_id: Optional[int] = None,
    success: bool = True,
    detail: Optional[str] = None,
    ip_address: Optional[str] = None,
    metadata: Optional[dict[str, Any]] = None,
) -> None:
    """Registra uma ação sem interromper o fluxo principal da aplicação."""
    import json
    try:
        with _transaction() as connection:
            connection.execute(
                """INSERT INTO audit_logs
                   (user_id, action, success, detail, ip_address, metadata, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    action,
                    1 if success else 0,
                    detail,
                    ip_address,
                    json.dumps(metadata or {}, ensure_ascii=False),
                    to_iso(utc_now()),
                ),
            )
    except sqlite3.Error:
        # Auditoria nunca deve derrubar um login ou uma operação de negócio.
        pass


def _transaction():
    from ..database.session import transaction
    return transaction(immediate=True)


def cleanup_expired_security_records() -> None:
    """Limpa tokens já expirados para o arquivo SQLite não crescer sem limite."""
    now = int(utc_now().timestamp())
    with _transaction() as connection:
        connection.execute("DELETE FROM revoked_tokens WHERE expires_at < ?", (now,))
        connection.execute(
            "DELETE FROM audit_logs WHERE created_at < datetime('now', '-180 days')"
        )
