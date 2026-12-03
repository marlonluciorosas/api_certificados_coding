"""Regras de negócio da autenticação (login com e-mail e senha)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..core.security import create_access_token, peek_token_claims, verify_password
from ..database.converters import to_iso
from ..database.session import get_connection, transaction
from ..models.entities import User
from ..repositories import user_repository
from .errors import UnauthorizedError
from .security_service import audit

MAX_LOGIN_FAILURES = 5
LOCK_MINUTES = 15


def _is_locked(email: str) -> bool:
    connection = get_connection()
    try:
        row = connection.execute(
            "SELECT locked_until FROM login_attempts WHERE email = ?", (email,)
        ).fetchone()
        if not row or not row["locked_until"]:
            return False
        try:
            locked_until = datetime.fromisoformat(row["locked_until"])
            return locked_until > datetime.now(timezone.utc)
        except ValueError:
            return False
    finally:
        connection.close()


def _register_failure(email: str) -> None:
    now = datetime.now(timezone.utc)
    lock_until = now + timedelta(minutes=LOCK_MINUTES)
    with transaction(immediate=True) as connection:
        row = connection.execute(
            "SELECT failed_count FROM login_attempts WHERE email = ?", (email,)
        ).fetchone()
        failures = int(row["failed_count"]) + 1 if row else 1
        connection.execute(
            """INSERT INTO login_attempts(email, failed_count, last_attempt, locked_until)
               VALUES (?, ?, ?, ?)
               ON CONFLICT(email) DO UPDATE SET
                 failed_count = excluded.failed_count,
                 last_attempt = excluded.last_attempt,
                 locked_until = excluded.locked_until""",
            (
                email,
                failures,
                to_iso(now),
                to_iso(lock_until) if failures >= MAX_LOGIN_FAILURES else None,
            ),
        )


def _clear_failures(email: str) -> None:
    with transaction(immediate=True) as connection:
        connection.execute("DELETE FROM login_attempts WHERE email = ?", (email,))


def authenticate(email: str, password: str) -> User:
    """Confere e-mail e senha sem revelar qual dado falhou."""
    normalized_email = email.strip().lower()
    if _is_locked(normalized_email):
        audit("login_blocked", success=False, detail="Conta temporariamente bloqueada")
        raise UnauthorizedError("Muitas tentativas. Aguarde alguns minutos e tente novamente.")

    connection = get_connection()
    try:
        user = user_repository.get_user_by_email(connection, normalized_email)
    finally:
        connection.close()

    if user is None or not user.is_active or not verify_password(password, user.password_hash):
        _register_failure(normalized_email)
        audit("login_failed", user_id=user.id if user else None, success=False)
        raise UnauthorizedError("E-mail ou senha incorretos.")

    _clear_failures(normalized_email)
    audit("login_success", user_id=user.id)
    return user


def login(email: str, password: str) -> tuple[User, str]:
    """Autentica e devolve o token JWT com jti único."""
    user = authenticate(email, password)
    token = create_access_token(user.id, role=user.role)
    audit("token_issued", user_id=user.id, metadata={"jti": peek_token_claims(token).get("jti")})
    return user, token
