"""Consultas agregadas usadas pelo painel administrativo."""
from __future__ import annotations

from ..database.converters import now_utc
from ..database.session import get_connection
from .errors import ForbiddenError, NotFoundError
from ..repositories import user_repository


def get_system_summary(actor_id: int) -> dict:
    """Devolve um retrato do banco sem carregar todas as entidades em memória."""
    connection = get_connection()
    try:
        actor = user_repository.get_user_by_id(connection, actor_id)
        if actor is None:
            raise NotFoundError("Usuário autenticado não encontrado.")
        if not actor.is_admin:
            raise ForbiddenError("Somente Administrador pode consultar o relatório geral.")

        row = connection.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM users) AS total_usuarios,
                (SELECT COUNT(*) FROM courses) AS total_cursos,
                (SELECT COUNT(*) FROM events) AS total_eventos,
                (SELECT COUNT(*) FROM events WHERE start_at > datetime('now')) AS eventos_futuros,
                (SELECT COUNT(*) FROM events WHERE start_at <= datetime('now')) AS eventos_finalizados,
                (SELECT COUNT(*) FROM registrations) AS total_inscricoes,
                (SELECT COUNT(*) FROM registrations WHERE status = 'inscrita') AS inscricoes_ativas,
                (SELECT COUNT(*) FROM registrations WHERE status = 'cancelada') AS inscricoes_canceladas,
                (SELECT COUNT(*) FROM registrations WHERE attended = 1) AS presencas_confirmadas
            """
        ).fetchone()
        roles = connection.execute(
            "SELECT role, COUNT(*) AS total FROM users GROUP BY role ORDER BY role"
        ).fetchall()
        courses = connection.execute(
            """
            SELECT COALESCE(c.code, 'SEM CURSO') AS code, COUNT(e.id) AS total
            FROM courses c
            LEFT JOIN events e ON e.course_id = c.id
            GROUP BY c.id, c.code
            ORDER BY c.code
            """
        ).fetchall()
        return {
            "generated_at": now_utc().isoformat(),
            "total_usuarios": int(row["total_usuarios"]),
            "total_cursos": int(row["total_cursos"]),
            "total_eventos": int(row["total_eventos"]),
            "eventos_futuros": int(row["eventos_futuros"]),
            "eventos_finalizados": int(row["eventos_finalizados"]),
            "total_inscricoes": int(row["total_inscricoes"]),
            "inscricoes_ativas": int(row["inscricoes_ativas"]),
            "inscricoes_canceladas": int(row["inscricoes_canceladas"]),
            "presencas_confirmadas": int(row["presencas_confirmadas"]),
            "usuarios_por_perfil": {item["role"]: int(item["total"]) for item in roles},
            "eventos_por_curso": {item["code"]: int(item["total"]) for item in courses},
        }
    finally:
        connection.close()
