"""Recursos de segurança: hash seguro de senhas e JWT HS256.

As senhas são armazenadas somente como PBKDF2-HMAC-SHA256 com salt aleatório.
Os tokens seguem o formato JWT padrão (header.payload.signature), são assinados
com a chave configurada em EVENTOS_SECRET_KEY e carregam expiração.

Implementação própria (sem bibliotecas externas de JWT) para demonstrar o
entendimento do formato e da assinatura HMAC-SHA256.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Any, Optional

from .config import settings

ALGORITHM = "pbkdf2_sha256"
JWT_ALGORITHM = "HS256"
JWT_TYPE = "JWT"
SALT_SIZE = 16


class TokenError(Exception):
    """Erro levantado quando o token é inválido, expirado ou adulterado."""


def hash_password(password: str) -> str:
    """Gera o hash da senha no formato algoritmo$iterações$sal$hash.

    - Salt aleatório de 16 bytes (evita rainbow tables).
    - PBKDF2-HMAC-SHA256 com muitas iterações (dificulta força bruta).
    - Formato legível para auditoria e migração futura.
    """
    salt = os.urandom(SALT_SIZE)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        settings.password_iterations,
    )
    return (
        f"{ALGORITHM}${settings.password_iterations}"
        f"${salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, stored_hash: str) -> bool:
    """Confere a senha digitada contra o hash salvo no banco.

    Usa comparação em tempo constante (hmac.compare_digest) para reduzir
    risco de timing attack.
    """
    if not stored_hash or stored_hash.count("$") != 3:
        return False
    algorithm, iterations, salt_hex, digest_hex = stored_hash.split("$")
    if algorithm != ALGORITHM:
        return False
    try:
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            bytes.fromhex(salt_hex),
            int(iterations),
        )
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode("ascii").rstrip("=")


def _decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _sign(value: str) -> str:
    signature = hmac.new(
        settings.secret_key.encode("utf-8"),
        value.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return _encode(signature)


def create_access_token(
    user_id: int,
    *,
    role: Optional[str] = None,
    expires_minutes: Optional[int] = None,
) -> str:
    """Cria um JWT HS256 com subject, role, emissão, expiração e jti.

    O jti (JWT ID) é um identificador único do token — útil para estudos
    futuros de revogação. A role é incluída para facilitar autorizações
    sem consulta extra ao banco em cenários simples.
    """
    minutes = (
        settings.token_expire_minutes if expires_minutes is None else expires_minutes
    )
    now = int(time.time())
    header = _encode(
        json.dumps(
            {"alg": JWT_ALGORITHM, "typ": JWT_TYPE},
            separators=(",", ":"),
        ).encode("utf-8")
    )
    payload_data: dict[str, Any] = {
        "sub": str(int(user_id)),
        "iat": now,
        "exp": now + minutes * 60,
        "jti": secrets.token_urlsafe(12),
    }
    if role:
        payload_data["role"] = role
    payload = _encode(
        json.dumps(payload_data, separators=(",", ":")).encode("utf-8")
    )
    signing_input = f"{header}.{payload}"
    return f"{signing_input}.{_sign(signing_input)}"


def decode_access_token_claims(token: str) -> dict[str, Any]:
    """Valida o JWT e devolve somente claims verificadas pela assinatura."""
    if not token or token.count(".") != 2:
        raise TokenError("Token JWT malformado.")
    encoded_header, encoded_payload, signature = token.split(".")
    signing_input = f"{encoded_header}.{encoded_payload}"
    if not hmac.compare_digest(_sign(signing_input), signature):
        raise TokenError("Assinatura do token não confere.")
    try:
        header = json.loads(_decode(encoded_header))
        data = json.loads(_decode(encoded_payload))
        if header.get("alg") != JWT_ALGORITHM or header.get("typ") != JWT_TYPE:
            raise TokenError("Cabeçalho JWT inválido.")
        user_id = int(data["sub"])
        expires_at = int(data["exp"])
        issued_at = int(data["iat"])
        jti = str(data["jti"])
    except TokenError:
        raise
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, json.JSONDecodeError):
        raise TokenError("Conteúdo do token inválido.") from None

    now = int(time.time())
    # Tolerância de 60s para pequenas diferenças de relógio.
    if issued_at > now + 60:
        raise TokenError("Token emitido em data inválida.")
    if expires_at <= now:
        raise TokenError("Token expirado. Faça login novamente.")
    if user_id <= 0 or not jti:
        raise TokenError("Token sem usuário válido.")
    return data


def decode_access_token(token: str) -> int:
    """Valida formato, algoritmo, assinatura e expiração e retorna o subject."""
    return int(decode_access_token_claims(token)["sub"])


def peek_token_claims(token: str) -> dict[str, Any]:
    """Lê o payload sem validar assinatura (apenas para debug/estudo).

    Não usar em produção para decisões de segurança.
    """
    if not token or token.count(".") != 2:
        return {}
    try:
        _, encoded_payload, _ = token.split(".")
        return json.loads(_decode(encoded_payload))
    except (ValueError, TypeError, json.JSONDecodeError, UnicodeDecodeError):
        return {}
