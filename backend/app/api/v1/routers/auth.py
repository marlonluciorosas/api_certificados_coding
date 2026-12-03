"""Rotas de autenticação."""
from __future__ import annotations

from fastapi import APIRouter, Depends, status

from ....core.config import settings
from ....core.deps import get_current_token, get_current_user
from ....models.entities import User
from ....schemas.auth import ChangePasswordRequest, LoginRequest, TokenResponse
from ....schemas.user import PermissionsRead, UserRead
from ....services import auth_service, user_service
from ....services.access_control import matrix_as_dict, permissions_for
from ....services.security_service import audit, revoke_token

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Faz login e devolve o token de acesso",
)
def login(payload: LoginRequest) -> TokenResponse:
    """Compara a senha digitada com o hash salvo e gera o token JWT."""
    user, token = auth_service.login(payload.email, payload.password)
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.token_expire_minutes,
        user=UserRead.model_validate(user),
    )


@router.get("/me", response_model=UserRead, summary="Mostra o usuário do token")
def eu(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead.model_validate(user)


@router.get(
    "/permissoes",
    response_model=PermissionsRead,
    summary="Lista as permissões do usuário logado",
)
def minhas_permissoes(user: User = Depends(get_current_user)) -> PermissionsRead:
    """Útil para o front-end decidir quais botões mostrar."""
    return PermissionsRead(user_id=user.id, role=user.role, permissions=permissions_for(user.role))


@router.get("/matriz", summary="Mostra a matriz de permissões por perfil")
def matriz_de_permissoes() -> dict[str, object]:
    """Pública de propósito: é a mesma tabela do MATRIZ_PERMISSOES.md."""
    return matrix_as_dict()


@router.post(
    "/change-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Troca a senha do usuário autenticado",
)
def trocar_senha(
    payload: ChangePasswordRequest,
    user: User = Depends(get_current_user),
) -> None:
    """Exige a senha atual e grava apenas o novo hash (nunca a senha em texto)."""
    user_service.change_password(
        user_id=user.id,
        current_password=payload.current_password,
        new_password=payload.new_password,
    )


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Revoga o token atual",
)
def logout(session: tuple[int, dict] = Depends(get_current_token)) -> None:
    """Invalida somente o JWT apresentado, sem expor seu conteúdo ao banco."""
    user_id, claims = session
    revoke_token(
        str(claims["jti"]),
        user_id,
        int(claims["exp"]),
        reason="logout",
    )
    audit("logout", user_id=user_id)
