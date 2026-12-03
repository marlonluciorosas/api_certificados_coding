"""Dependências de autenticação e autorização usadas pelas rotas.

Resumo de quem devolve o quê:

- 401 Unauthorized -> não deu para saber QUEM é o usuário: sem token, token
  inválido/expirado/revogado, usuário apagado ou conta desativada.
- 403 Forbidden    -> sabemos quem é, mas o perfil dele não pode fazer aquilo.

Na 1ª parcial várias rotas usavam só `get_current_user_id`, que valida o token
mas não olha o banco. Com isso, um usuário desativado ainda conseguia usar o
token antigo em algumas rotas. Agora todas as rotas protegidas passam por
`get_current_user`, que também confere se a conta existe e está ativa.
"""
from __future__ import annotations

from typing import Callable, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from ..database.session import get_connection
from ..models.entities import User, UserRole
from ..services import user_service
from ..services.access_control import Permission, has_permission
from ..services.errors import NotFoundError
from ..services.security_service import is_token_revoked
from .security import TokenError, decode_access_token_claims

bearer_scheme = HTTPBearer(
    auto_error=False,
    scheme_name="BearerAuth",
    description="Use o access_token recebido em POST /api/v1/auth/login.",
)


def _unauthorized(detail: str) -> HTTPException:
    # O cabeçalho WWW-Authenticate é o que a RFC pede junto com o 401.
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def _forbidden(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=detail)


def _claims_from_credentials(credentials: Optional[HTTPAuthorizationCredentials]) -> dict:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Autenticação obrigatória. Envie Authorization: Bearer <token>.")
    try:
        claims = decode_access_token_claims(credentials.credentials.strip())
        connection = get_connection()
        try:
            if is_token_revoked(connection, str(claims["jti"])):
                raise TokenError("Token revogado. Faça login novamente.")
        finally:
            connection.close()
        return claims
    except TokenError as error:
        raise _unauthorized(str(error)) from error


def get_current_user_id(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> int:
    """Valida o JWT Bearer (assinatura, validade e revogação) e devolve o id."""
    return int(_claims_from_credentials(credentials)["sub"])


def get_current_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> tuple[int, dict]:
    """Retorna o id e as claims do token (usado no logout)."""
    claims = _claims_from_credentials(credentials)
    return int(claims["sub"]), claims


def _load_active_user(user_id: int) -> User:
    try:
        user = user_service.get_user(user_id)
    except NotFoundError as error:
        raise _unauthorized("Usuário do token não existe mais.") from error
    if not user.is_active:
        raise _unauthorized("Conta desativada. Entre em contato com a administração.")
    return user


def get_current_user(user_id: int = Depends(get_current_user_id)) -> User:
    """Carrega o usuário do token. Token de conta apagada/desativada vira 401."""
    return _load_active_user(user_id)


def get_optional_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> Optional[User]:
    """Igual ao get_current_user, mas aceita requisição sem token (devolve None).

    Se o token foi enviado e está errado, continua sendo 401: não faz sentido
    ignorar um token inválido em silêncio.
    """
    if credentials is None:
        return None
    return _load_active_user(get_current_user_id(credentials))


def require_permission(permission: Permission) -> Callable[..., User]:
    """Cria uma dependência que exige uma permissão da matriz.

    Exemplo de uso numa rota:

        user: User = Depends(require_permission(Permission.VIEW_REPORTS))

    Primeiro o FastAPI resolve `get_current_user` (que pode dar 401) e só depois
    confere a permissão (que pode dar 403). Essa ordem é o que garante a
    diferença certa entre os dois erros.
    """

    def dependency(user: User = Depends(get_current_user)) -> User:
        if not has_permission(user, permission):
            raise _forbidden(
                f"O perfil '{user.role}' não tem a permissão '{permission.value}'."
            )
        return user

    # Nome diferente para cada permissão ajuda na hora de debugar.
    dependency.__name__ = f"require_{permission.value}"
    return dependency


def require_roles(*roles: UserRole) -> Callable[..., User]:
    """Alternativa simples: libera a rota só para os perfis informados."""
    allowed = {role.value for role in roles}

    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise _forbidden("Seu perfil não pode acessar este recurso.")
        return user

    return dependency


def require_admin(user: User = Depends(get_current_user)) -> User:
    """Atalho para rotas exclusivas do administrador."""
    if not user.is_admin:
        raise _forbidden("Apenas administradores podem executar esta operação.")
    return user
