-- Estrutura do banco do Sistema de Eventos Acadêmicos.
-- Este arquivo é lido por app/database/schema.py e executado pelo SQLite.
-- Todas as tabelas usam "IF NOT EXISTS" para poder rodar várias vezes.

PRAGMA foreign_keys = ON;

-- Usuários: senha apenas em hash, e-mail único (case-insensitive).
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL CHECK (length(trim(name)) >= 2),
    email         TEXT NOT NULL COLLATE NOCASE UNIQUE,
    password_hash TEXT NOT NULL CHECK (length(password_hash) > 20),
    role          TEXT NOT NULL CHECK (role IN ('participante', 'professor', 'admin')),
    department    TEXT NOT NULL DEFAULT 'Acadêmico'
                  CHECK (length(trim(department)) >= 2),
    course_id     INTEGER,
    is_active     INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at    TEXT NOT NULL,
    updated_at    TEXT,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
);

-- Cursos da faculdade (ADS, Ciência da Computação, etc.).
CREATE TABLE IF NOT EXISTS courses (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT NOT NULL CHECK (length(trim(name)) >= 3),
    code           TEXT NOT NULL COLLATE NOCASE UNIQUE CHECK (length(trim(code)) >= 2),
    coordinator_id INTEGER,
    created_at     TEXT NOT NULL,
    FOREIGN KEY (coordinator_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Eventos: cada evento pertence a um curso e tem um responsável.
CREATE TABLE IF NOT EXISTS events (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    title          TEXT NOT NULL CHECK (length(trim(title)) >= 3),
    description    TEXT NOT NULL DEFAULT '',
    start_at       TEXT NOT NULL,
    location       TEXT NOT NULL CHECK (length(trim(location)) >= 2),
    capacity       INTEGER NOT NULL CHECK (capacity > 0),
    duration_hours REAL NOT NULL CHECK (duration_hours > 0),
    responsible_id INTEGER NOT NULL,
    course_id      INTEGER,
    created_at     TEXT NOT NULL,
    FOREIGN KEY (responsible_id) REFERENCES users(id) ON DELETE RESTRICT,
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE SET NULL
);

-- Inscrições: o UNIQUE(user_id, event_id) é a última proteção da RN01,
-- mesmo se dois pedidos chegarem juntos.
CREATE TABLE IF NOT EXISTS registrations (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,
    event_id     INTEGER NOT NULL,
    status       TEXT NOT NULL DEFAULT 'inscrita'
                 CHECK (status IN ('inscrita', 'cancelada')),
    attended     INTEGER NOT NULL DEFAULT 0 CHECK (attended IN (0, 1)),
    created_at   TEXT NOT NULL,
    cancelled_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    UNIQUE (user_id, event_id)
);



-- Índices para as consultas mais comuns (listagens e contagens de vagas).
CREATE INDEX IF NOT EXISTS idx_registrations_event_status
    ON registrations(event_id, status);
CREATE INDEX IF NOT EXISTS idx_registrations_user
    ON registrations(user_id);
CREATE INDEX IF NOT EXISTS idx_events_course
    ON events(course_id);
CREATE INDEX IF NOT EXISTS idx_users_course
    ON users(course_id);
CREATE INDEX IF NOT EXISTS idx_events_start
    ON events(start_at);

-- Segurança: permite invalidar um JWT específico no logout sem guardar o token.
CREATE TABLE IF NOT EXISTS revoked_tokens (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    jti         TEXT NOT NULL UNIQUE,
    user_id     INTEGER NOT NULL,
    expires_at  INTEGER NOT NULL,
    revoked_at  TEXT NOT NULL,
    reason      TEXT NOT NULL DEFAULT 'logout',
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- Auditoria mínima para apresentação e investigação de ações importantes.
CREATE TABLE IF NOT EXISTS audit_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    action      TEXT NOT NULL,
    success     INTEGER NOT NULL DEFAULT 1 CHECK (success IN (0, 1)),
    detail      TEXT,
    ip_address  TEXT,
    metadata    TEXT NOT NULL DEFAULT '{}',
    created_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

-- Contador persistido de falhas: sobrevive ao reinício do servidor.
CREATE TABLE IF NOT EXISTS login_attempts (
    email          TEXT PRIMARY KEY COLLATE NOCASE,
    failed_count   INTEGER NOT NULL DEFAULT 0,
    last_attempt   TEXT NOT NULL,
    locked_until   TEXT
);

CREATE INDEX IF NOT EXISTS idx_revoked_tokens_jti ON revoked_tokens(jti);
CREATE INDEX IF NOT EXISTS idx_audit_logs_created ON audit_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_audit_logs_user ON audit_logs(user_id);

-- ================================================================
-- Modelo acadêmico expandido (mantém as tabelas originais compatíveis)
-- ================================================================

CREATE TABLE IF NOT EXISTS academic_departments (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT NOT NULL COLLATE NOCASE UNIQUE,
    name        TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL DEFAULT '',
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at  TEXT NOT NULL,
    updated_at  TEXT
);

CREATE TABLE IF NOT EXISTS campuses (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE,
    address     TEXT NOT NULL DEFAULT '',
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS venues (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    campus_id      INTEGER NOT NULL,
    building       TEXT NOT NULL DEFAULT '',
    room           TEXT NOT NULL,
    name           TEXT NOT NULL,
    capacity       INTEGER NOT NULL CHECK (capacity > 0),
    is_accessible  INTEGER NOT NULL DEFAULT 1 CHECK (is_accessible IN (0, 1)),
    resources      TEXT NOT NULL DEFAULT '{}',
    is_active      INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    created_at     TEXT NOT NULL,
    UNIQUE (campus_id, building, room),
    FOREIGN KEY (campus_id) REFERENCES campuses(id) ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS event_categories (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT NOT NULL DEFAULT '',
    color       TEXT NOT NULL DEFAULT '#2563EB',
    is_active   INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS event_tags (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS event_tag_links (
    event_id    INTEGER NOT NULL,
    tag_id      INTEGER NOT NULL,
    PRIMARY KEY (event_id, tag_id),
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (tag_id) REFERENCES event_tags(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS event_speakers (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id       INTEGER NOT NULL,
    user_id        INTEGER,
    name           TEXT NOT NULL,
    email          TEXT,
    bio            TEXT NOT NULL DEFAULT '',
    organization   TEXT NOT NULL DEFAULT '',
    role           TEXT NOT NULL DEFAULT 'Palestrante',
    created_at     TEXT NOT NULL,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS event_sessions (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id       INTEGER NOT NULL,
    venue_id       INTEGER,
    title          TEXT NOT NULL,
    description    TEXT NOT NULL DEFAULT '',
    starts_at      TEXT NOT NULL,
    ends_at        TEXT NOT NULL,
    sequence_no    INTEGER NOT NULL DEFAULT 1 CHECK (sequence_no > 0),
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (venue_id) REFERENCES venues(id) ON DELETE SET NULL,
    CHECK (ends_at > starts_at),
    UNIQUE (event_id, sequence_no)
);

CREATE TABLE IF NOT EXISTS registration_history (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_id  INTEGER NOT NULL,
    from_status      TEXT,
    to_status        TEXT NOT NULL CHECK (to_status IN ('inscrita', 'cancelada', 'concluida', 'lista_espera')),
    changed_by       INTEGER,
    reason           TEXT NOT NULL DEFAULT '',
    changed_at       TEXT NOT NULL,
    FOREIGN KEY (registration_id) REFERENCES registrations(id) ON DELETE CASCADE,
    FOREIGN KEY (changed_by) REFERENCES users(id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS attendance_records (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_id  INTEGER NOT NULL,
    session_id       INTEGER,
    marked_by        INTEGER,
    attended         INTEGER NOT NULL DEFAULT 1 CHECK (attended IN (0, 1)),
    check_in_at      TEXT,
    check_out_at     TEXT,
    notes            TEXT NOT NULL DEFAULT '',
    created_at       TEXT NOT NULL,
    updated_at       TEXT,
    FOREIGN KEY (registration_id) REFERENCES registrations(id) ON DELETE CASCADE,
    FOREIGN KEY (session_id) REFERENCES event_sessions(id) ON DELETE CASCADE,
    FOREIGN KEY (marked_by) REFERENCES users(id) ON DELETE SET NULL,
    UNIQUE (registration_id, session_id)
);

CREATE TABLE IF NOT EXISTS certificates (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    registration_id  INTEGER NOT NULL UNIQUE,
    certificate_code TEXT NOT NULL UNIQUE COLLATE NOCASE,
    workload_hours   REAL NOT NULL CHECK (workload_hours > 0),
    issued_at        TEXT NOT NULL,
    verification_hash TEXT NOT NULL,
    revoked_at       TEXT,
    revoked_reason   TEXT,
    FOREIGN KEY (registration_id) REFERENCES registrations(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS waitlist_entries (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    position    INTEGER NOT NULL CHECK (position > 0),
    status      TEXT NOT NULL DEFAULT 'aguardando'
                CHECK (status IN ('aguardando', 'convocado', 'convertida', 'cancelada')),
    created_at  TEXT NOT NULL,
    updated_at  TEXT,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE (event_id, user_id),
    UNIQUE (event_id, position)
);

CREATE TABLE IF NOT EXISTS notifications (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    type        TEXT NOT NULL DEFAULT 'sistema',
    title       TEXT NOT NULL,
    message     TEXT NOT NULL,
    reference_type TEXT,
    reference_id INTEGER,
    read_at     TEXT,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS event_feedback (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id    INTEGER NOT NULL,
    user_id     INTEGER NOT NULL,
    rating      INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment     TEXT NOT NULL DEFAULT '',
    is_public   INTEGER NOT NULL DEFAULT 0 CHECK (is_public IN (0, 1)),
    created_at  TEXT NOT NULL,
    updated_at  TEXT,
    FOREIGN KEY (event_id) REFERENCES events(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE (event_id, user_id)
);

CREATE TABLE IF NOT EXISTS course_prerequisites (
    course_id        INTEGER NOT NULL,
    prerequisite_id  INTEGER NOT NULL,
    minimum_grade    REAL,
    PRIMARY KEY (course_id, prerequisite_id),
    CHECK (course_id <> prerequisite_id),
    FOREIGN KEY (course_id) REFERENCES courses(id) ON DELETE CASCADE,
    FOREIGN KEY (prerequisite_id) REFERENCES courses(id) ON DELETE CASCADE
);

-- RBAC persistido: a matriz em Python continua útil para autorização rápida,
-- mas o banco passa a ter um catálogo consultável de papéis e permissões.
CREATE TABLE IF NOT EXISTS roles (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT NOT NULL DEFAULT '',
    is_system   INTEGER NOT NULL DEFAULT 0 CHECK (is_system IN (0, 1))
);

CREATE TABLE IF NOT EXISTS permissions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT NOT NULL UNIQUE COLLATE NOCASE,
    description TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS role_permissions (
    role_id       INTEGER NOT NULL,
    permission_id INTEGER NOT NULL,
    PRIMARY KEY (role_id, permission_id),
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE,
    FOREIGN KEY (permission_id) REFERENCES permissions(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_venues_campus ON venues(campus_id);
CREATE INDEX IF NOT EXISTS idx_event_tag_links_tag ON event_tag_links(tag_id);
CREATE INDEX IF NOT EXISTS idx_event_speakers_event ON event_speakers(event_id);
CREATE INDEX IF NOT EXISTS idx_event_sessions_event ON event_sessions(event_id);
CREATE INDEX IF NOT EXISTS idx_registration_history_registration ON registration_history(registration_id);
CREATE INDEX IF NOT EXISTS idx_attendance_registration ON attendance_records(registration_id);
CREATE INDEX IF NOT EXISTS idx_certificates_code ON certificates(certificate_code);
CREATE INDEX IF NOT EXISTS idx_waitlist_event_status ON waitlist_entries(event_id, status, position);
CREATE INDEX IF NOT EXISTS idx_notifications_user_read ON notifications(user_id, read_at);
CREATE INDEX IF NOT EXISTS idx_feedback_event ON event_feedback(event_id);
