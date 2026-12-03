"""Consultas agregadas do catálogo acadêmico expandido."""
from __future__ import annotations

import sqlite3


TABLE_METRICS = (
    "academic_departments",
    "campuses",
    "venues",
    "event_categories",
    "event_tags",
    "event_speakers",
    "event_sessions",
    "registration_history",
    "attendance_records",
    "certificates",
    "waitlist_entries",
    "notifications",
    "event_feedback",
    "course_prerequisites",
    "roles",
    "permissions",
)


def catalog_metrics(connection: sqlite3.Connection) -> dict[str, int]:
    """Devolve contagens seguras de tabelas conhecidas, sem SQL vindo do usuário."""
    return {
        table: int(
            connection.execute(f"SELECT COUNT(*) AS total FROM {table}").fetchone()["total"]
        )
        for table in TABLE_METRICS
    }


def event_insights(connection: sqlite3.Connection) -> dict[str, int]:
    """Indicadores agregados úteis para apresentação e diagnóstico."""
    rows = connection.execute(
        """SELECT
             COALESCE(SUM(CASE WHEN status = 'publicado' THEN 1 ELSE 0 END), 0) AS publicados,
             COALESCE(SUM(CASE WHEN registration_deadline IS NOT NULL
                                AND registration_deadline < datetime('now')
                               THEN 1 ELSE 0 END), 0) AS prazo_encerrado,
             COALESCE(SUM(CASE WHEN category_id IS NOT NULL THEN 1 ELSE 0 END), 0) AS categorizados
           FROM events"""
    ).fetchone()
    return {key: int(rows[key]) for key in ("publicados", "prazo_encerrado", "categorizados")}
