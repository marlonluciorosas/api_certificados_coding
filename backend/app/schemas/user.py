"""Schemas de usuário: validam a entrada e organizam a saída da API."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..models.entities import UserRole

EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


class UserCreate(BaseModel):
    """Dados para cadastrar um usuário (RN08 e RS03)."""

    model_config = ConfigDict(
        str_strip_whitespace=True,
        json_schema_extra={
            "examples": [
                {
                    "name": "Novo Aluno",
                    "email": "novo.aluno@aluno.faculdade.edu",
                    "password": "aluno123",
                    "role": "participante",
                    "department": "Acadêmico",
                    "course_id": 1,
                }
            ]
        },
    )

    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=6, max_length=128)
    role: UserRole = UserRole.PARTICIPANTE
    department: str = Field(default="Acadêmico", min_length=2, max_length=100)
    course_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not EMAIL_PATTERN.fullmatch(value):
            raise ValueError("Informe um endereço de e-mail válido.")
        return value

    @field_validator("password")
    @classmethod
    def password_must_be_strong_enough(cls, value: str) -> str:
        """A senha precisa ter letra e número."""
        if not any(char.isalpha() for char in value):
            raise ValueError("A senha deve conter pelo menos uma letra.")
        if not any(char.isdigit() for char in value):
            raise ValueError("A senha deve conter pelo menos um número.")
        return value


class UserRead(BaseModel):
    """Usuário devolvido pela API. Repare que a senha nunca aparece aqui."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole
    department: str
    course_id: Optional[int] = None
    course_name: Optional[str] = None
    is_active: bool = True
    created_at: datetime


class UserUpdate(BaseModel):
    """Campos que podem ser alterados no PATCH /usuarios/{id}.

    E-mail e senha ficam de fora de propósito: senha tem rota própria
    (/auth/change-password) e o e-mail é o login do usuário.
    """

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",  # campo desconhecido (ex.: "is_admin") vira erro 422
        json_schema_extra={"examples": [{"name": "Ana Paula Ribeiro", "department": "ADS"}]},
    )

    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    department: Optional[str] = Field(default=None, min_length=2, max_length=100)
    course_id: Optional[int] = Field(default=None, gt=0)
    role: Optional[UserRole] = None


class PermissionsRead(BaseModel):
    """Resposta do GET /auth/permissoes."""

    user_id: int
    role: UserRole
    permissions: list[str]
