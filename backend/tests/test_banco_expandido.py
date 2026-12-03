from __future__ import annotations

from api_certificados_coding.backend.app.database.session import get_connection, init_db
from api_certificados_coding.backend.app.repositories.catalog_repository import catalog_metrics, event_insights


def test_expanded_schema_is_available():
    init_db()
    connection = get_connection()
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        expected = {
            "academic_departments", "campuses", "venues", "event_categories",
            "event_tags", "event_speakers", "event_sessions",
            "registration_history", "attendance_records", "certificates",
            "waitlist_entries", "notifications", "event_feedback",
            "course_prerequisites", "roles", "permissions", "role_permissions",
        }
        assert expected <= tables
    finally:
        connection.close()


def test_catalog_metrics_are_numeric_and_safe():
    init_db()
    connection = get_connection()
    try:
        metrics = catalog_metrics(connection)
        insights = event_insights(connection)
        assert all(isinstance(value, int) for value in metrics.values())
        assert set(insights) == {"publicados", "prazo_encerrado", "categorizados"}
    finally:
        connection.close()
