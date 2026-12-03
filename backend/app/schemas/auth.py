"""Schemas de autenticação."""
from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .user import UserRead


class LoginRequest(BaseModel):
    """Dados do login."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {"email": "victor.araujo@faculdade.edu", "password": "admin123"}
            ]
        },
    )

    email: str = Field(min_length=5, max_length=254, description="E-mail da conta cadastrada.")
    password: str = Field(min_length=1, max_length=128, description="Senha da conta.")


class TokenResponse(BaseModel):
    """Resposta do login: o token e os dados de quem entrou."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserRead


class ChangePasswordRequest(BaseModel):
    """Troca de senha do usuário autenticado."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "current_password": "admin123",
                    "new_password": "novaSenha99",
                }
            ]
        },
    )

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)
