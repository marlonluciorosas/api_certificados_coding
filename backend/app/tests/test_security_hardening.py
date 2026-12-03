from __future__ import annotations

from api_certificados_coding.backend.app.core.security import create_access_token, decode_access_token, peek_token_claims
from api_certificados_coding.backend.app.services.access_control import Permission, permissions_for


def test_jwt_contains_unique_jti_and_is_decodable():
    first = create_access_token(10, role="participante")
    second = create_access_token(10, role="participante")
    assert peek_token_claims(first)["jti"] != peek_token_claims(second)["jti"]
    assert decode_access_token(first) == 10


def test_permission_matrix_is_explicit():
    assert Permission.MANAGE_USERS.value in permissions_for("admin")
    assert Permission.MANAGE_USERS.value not in permissions_for("participante")
    assert Permission.MANAGE_OWN_EVENTS.value in permissions_for("professor")
