"""Dados de exemplo para o banco (usuários, senhas, cursos, eventos e inscrições).

Para que serve: quando o professor (ou eu) abrir o /docs, já existem dados para
testar sem precisar cadastrar tudo na mão.

Como rodar:
    python popular_banco.py              # completa o que faltar
    python popular_banco.py --recriar    # apaga tudo e cria novamente
    python -m app.database.seed          # a mesma coisa, pelo módulo

As datas dos eventos são calculadas a partir de hoje (alguns já terminaram e
outros ainda vão acontecer), então o exemplo nunca "envelhece".
"""
from __future__ import annotations

import argparse
import hashlib
import random
from dataclasses import dataclass
from datetime import timedelta
from typing import Optional

from ..core.config import settings
from ..core.security import hash_password
from ..models.entities import RegistrationStatus, UserRole
from ..repositories import (
    course_repository,
    event_repository,
    registration_repository,
    user_repository,
)
from .converters import now_utc
from .session import clear_database, get_connection, init_db, transaction

# ---------------------------------------------------------------------------
# Usuários (a senha é gravada como hash, nunca em texto puro)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SeedUser:
    name: str
    email: str
    password: str
    role: str
    course_code: Optional[str] = None


SEED_USERS: tuple[SeedUser, ...] = (
    SeedUser(
        "Victor Ricardo Batista de Araújo",
        "victor.araujo@faculdade.edu",
        "admin123",
        UserRole.ADMIN.value,
    ),
    SeedUser(
        "Carla Mendes",
        "carla.mendes@faculdade.edu",
        "prof123",
        UserRole.PROFESSOR.value,
        "ADS",
    ),
    SeedUser(
        "Rafael Souza",
        "rafael.souza@faculdade.edu",
        "prof123",
        UserRole.PROFESSOR.value,
        "ADS",
    ),
    SeedUser(
        "Juliana Lima",
        "juliana.lima@faculdade.edu",
        "prof123",
        UserRole.PROFESSOR.value,
        "CC",
    ),
    SeedUser(
        "Marcos Vinícius Prado",
        "marcos.prado@faculdade.edu",
        "prof123",
        UserRole.PROFESSOR.value,
        "REDES",
    ),
    SeedUser(
        "Patrícia Andrade",
        "patricia.andrade@faculdade.edu",
        "prof123",
        UserRole.PROFESSOR.value,
        "SI",
    ),
    SeedUser("Ana Paula Ribeiro", "ana.ribeiro@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "ADS"),
    SeedUser("Bruno Ferreira", "bruno.ferreira@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "ADS"),
    SeedUser("Camila Rocha", "camila.rocha@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "ADS"),
    SeedUser("Diego Santos", "diego.santos@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "ADS"),
    SeedUser("Eduarda Alves", "eduarda.alves@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "CC"),
    SeedUser("Felipe Gomes", "felipe.gomes@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "CC"),
    SeedUser("Gabriela Nunes", "gabriela.nunes@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "CC"),
    SeedUser("Henrique Dias", "henrique.dias@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "SI"),
    SeedUser("Isabela Moraes", "isabela.moraes@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "SI"),
    SeedUser("João Pedro Martins", "joao.martins@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "REDES"),
    SeedUser("Karina Lopes", "karina.lopes@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "REDES"),
    SeedUser("Lucas Barbosa", "lucas.barbosa@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "ADS"),
    SeedUser("Mariana Teixeira", "mariana.teixeira@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "ADS"),
    SeedUser("Nathália Campos", "nathalia.campos@aluno.faculdade.edu", "aluno123", UserRole.PARTICIPANTE.value, "CC"),
)

# Cadastros adicionais para deixar o banco parecido com um ambiente acadêmico real.
# A lista original continua intacta para preservar os logins usados na atividade.
EXTRA_SEED_USERS: tuple[SeedUser, ...] = (
    SeedUser("Fernanda Alves", "fernanda.alves@faculdade.edu", "prof123", UserRole.PROFESSOR.value, "ES"),
    SeedUser("Gustavo Neri", "gustavo.neri@faculdade.edu", "prof123", UserRole.PROFESSOR.value, "BD"),
    SeedUser("Helena Costa", "helena.costa@faculdade.edu", "prof123", UserRole.PROFESSOR.value, "JD"),
    SeedUser("Igor Martins", "igor.martins@faculdade.edu", "prof123", UserRole.PROFESSOR.value, "GTI"),
) + tuple(
    SeedUser(
        f"Aluno de Demonstração {numero:02d}",
        f"aluno{numero:02d}@aluno.faculdade.edu",
        "aluno123",
        UserRole.PARTICIPANTE.value,
        ("ADS", "CC", "SI", "REDES", "ES", "BD", "JD", "GTI")[(numero - 1) % 8],
    )
    for numero in range(1, 57)
)
ALL_SEED_USERS = SEED_USERS + EXTRA_SEED_USERS


def _department_for_seed(seed: SeedUser) -> str:
    """Define um departamento acadêmico sem expor a senha do usuário."""
    if seed.role == UserRole.ADMIN.value:
        return "Administração"
    if seed.role == UserRole.PROFESSOR.value:
        return "Docência"
    return "Graduação"


# ---------------------------------------------------------------------------
# Cursos
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SeedCourse:
    name: str
    code: str
    coordinator_email: str


SEED_COURSES: tuple[SeedCourse, ...] = (
    SeedCourse("Análise e Desenvolvimento de Sistemas", "ADS", "carla.mendes@faculdade.edu"),
    SeedCourse("Ciência da Computação", "CC", "juliana.lima@faculdade.edu"),
    SeedCourse("Sistemas de Informação", "SI", "patricia.andrade@faculdade.edu"),
    SeedCourse("Redes de Computadores", "REDES", "marcos.prado@faculdade.edu"),
)

SEED_COURSES = SEED_COURSES + (
    SeedCourse("Engenharia de Software", "ES", "fernanda.alves@faculdade.edu"),
    SeedCourse("Banco de Dados", "BD", "gustavo.neri@faculdade.edu"),
    SeedCourse("Jogos Digitais", "JD", "helena.costa@faculdade.edu"),
    SeedCourse("Gestão da Tecnologia da Informação", "GTI", "igor.martins@faculdade.edu"),
)

# ---------------------------------------------------------------------------
# Eventos (days_from_now: negativo = já aconteceu)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class SeedEvent:
    key: str
    title: str
    description: str
    course_code: Optional[str]
    responsible_email: str
    days_from_now: float
    duration_hours: float
    capacity: int
    location: str


SEED_EVENTS: tuple[SeedEvent, ...] = (
    SeedEvent(
        "semtec",
        "Semana Acadêmica de Tecnologia 2026",
        "Cinco dias de palestras, minicursos e apresentação dos trabalhos dos alunos.",
        "ADS",
        "carla.mendes@faculdade.edu",
        -45,
        20.0,
        200,
        "Auditório Principal",
    ),
    SeedEvent(
        "fastapi",
        "Workshop de FastAPI e APIs REST",
        "Construção de uma API completa com validação de dados e banco SQLite.",
        "ADS",
        "rafael.souza@faculdade.edu",
        -20,
        8.0,
        30,
        "Laboratório 03",
    ),
    SeedEvent(
        "maratona",
        "Maratona de Programação Interna",
        "Competição em equipes com problemas de lógica e estruturas de dados.",
        "CC",
        "juliana.lima@faculdade.edu",
        -10,
        5.0,
        20,
        "Laboratório 05",
    ),
    SeedEvent(
        "lgpd",
        "Oficina de LGPD e Proteção de Dados",
        "Como tratar dados pessoais em projetos acadêmicos e profissionais.",
        "SI",
        "patricia.andrade@faculdade.edu",
        -4,
        3.0,
        30,
        "Sala 204",
    ),
    SeedEvent(
        "git",
        "Minicurso de Git e GitHub",
        "Versionamento de código, ramos e revisão de código em equipe.",
        "ADS",
        "rafael.souza@faculdade.edu",
        7,
        4.0,
        25,
        "Laboratório 02",
    ),
    SeedEvent(
        "ml",
        "Introdução ao Machine Learning",
        "Primeiros passos com Python, dados e treinamento de modelos simples.",
        "CC",
        "juliana.lima@faculdade.edu",
        12,
        6.0,
        40,
        "Laboratório de Inteligência Artificial",
    ),
    SeedEvent(
        "seginfo",
        "Segurança da Informação na Prática",
        "Testes de invasão em ambiente controlado e boas práticas de proteção.",
        "REDES",
        "marcos.prado@faculdade.edu",
        18,
        8.0,
        35,
        "Laboratório de Redes",
    ),
    SeedEvent(
        "carreira",
        "Palestra: Carreira em Tecnologia",
        "Conversa com profissionais sobre mercado de trabalho e primeiras vagas.",
        "SI",
        "patricia.andrade@faculdade.edu",
        21,
        2.0,
        100,
        "Auditório B",
    ),
    SeedEvent(
        "docker",
        "Curso de Docker para Iniciantes",
        "Containers, imagens e publicação de aplicações.",
        "ADS",
        "rafael.souza@faculdade.edu",
        25,
        6.0,
        20,
        "Laboratório 01",
    ),
    SeedEvent(
        "hackathon",
        "Hackathon Faculdade 2026",
        "Trinta horas de desenvolvimento em equipe com desafio real proposto por empresa parceira.",
        "CC",
        "juliana.lima@faculdade.edu",
        40,
        30.0,
        60,
        "Espaço Maker",
    ),
)


SEED_EVENTS = SEED_EVENTS + (
    SeedEvent("devops", "Laboratório de DevOps e Integração Contínua", "Práticas de automação, testes e publicação de aplicações.", "ES", "fernanda.alves@faculdade.edu", 5, 6.0, 35, "Laboratório 04"),
    SeedEvent("sql", "Modelagem SQL e Consultas Avançadas", "Modelagem relacional, índices e consultas para sistemas acadêmicos.", "BD", "gustavo.neri@faculdade.edu", 9, 5.0, 30, "Laboratório 06"),
    SeedEvent("uxgames", "Design de Experiência para Jogos", "Prototipação de interfaces e mecânicas para jogos digitais.", "JD", "helena.costa@faculdade.edu", 14, 4.0, 25, "Sala Criativa"),
    SeedEvent("governanca", "Governança e Projetos de TI", "Planejamento, indicadores e governança de serviços de tecnologia.", "GTI", "igor.martins@faculdade.edu", 19, 3.0, 50, "Auditório C"),
    SeedEvent("python", "Python Aplicado a Dados", "Tratamento de dados e automações usando Python.", "ES", "fernanda.alves@faculdade.edu", 27, 8.0, 40, "Laboratório 04"),
    SeedEvent("analytics", "Indicadores e Analytics na Faculdade", "Como transformar dados acadêmicos em indicadores úteis.", "GTI", "igor.martins@faculdade.edu", 33, 4.0, 45, "Auditório C"),
    SeedEvent("mobile", "Desenvolvimento de Aplicativos Móveis", "Conceitos de APIs, telas e publicação de aplicativos.", "ES", "fernanda.alves@faculdade.edu", -18, 8.0, 35, "Laboratório 04"),
    SeedEvent("redes2", "Redes sem Fio e Infraestrutura", "Configuração, segurança e diagnóstico de redes sem fio.", "REDES", "marcos.prado@faculdade.edu", -12, 6.0, 30, "Laboratório de Redes"),
    SeedEvent("bdpratica", "Projeto Prático de Banco de Dados", "Oficina de construção de um banco completo para uma aplicação.", "BD", "gustavo.neri@faculdade.edu", -7, 5.0, 28, "Laboratório 06"),
    SeedEvent("gamejam", "Game Jam de Inovação", "Desenvolvimento colaborativo de protótipos em equipe.", "JD", "helena.costa@faculdade.edu", 42, 24.0, 60, "Espaço Maker"),
    SeedEvent("carreira2", "Portfólio e Primeiro Emprego", "Como organizar projetos acadêmicos e apresentar suas habilidades.", None, "victor.araujo@faculdade.edu", 48, 2.0, 150, "Auditório Principal"),
    SeedEvent("integracao", "Encontro de Integração dos Cursos", "Atividade institucional com participação de todos os cursos.", None, "victor.araujo@faculdade.edu", 55, 3.0, 250, "Quadra Poliesportiva"),
)


ALL_SEED_COURSES = SEED_COURSES
ALL_SEED_EVENTS = SEED_EVENTS

def _ensure_users(connection, course_by_code: dict[str, int]) -> dict[str, int]:
    """Cadastra os usuários que ainda não existem e devolve e-mail -> id."""
    users_by_email: dict[str, int] = {}

    for seed in ALL_SEED_USERS:
        existing = user_repository.get_user_by_email(connection, seed.email)
        if existing is not None:
            users_by_email[seed.email] = existing.id
            continue

        course_id = course_by_code.get(seed.course_code or "")
        user_id = user_repository.insert_user(
            connection,
            name=seed.name,
            email=seed.email,
            password_hash=hash_password(seed.password),
            role=seed.role,
            department=_department_for_seed(seed),
            course_id=course_id,
            created_at=now_utc(),
        )
        users_by_email[seed.email] = user_id

    return users_by_email


def _ensure_courses(connection, users_by_email: dict[str, int]) -> dict[str, int]:
    """Cadastra os cursos que ainda não existem e devolve sigla -> id."""
    courses_by_code: dict[str, int] = {}

    for seed in ALL_SEED_COURSES:
        existing = course_repository.get_course_by_code(connection, seed.code)
        if existing is not None:
            courses_by_code[seed.code] = existing.id
            continue

        course_id = course_repository.insert_course(
            connection,
            name=seed.name,
            code=seed.code,
            coordinator_id=users_by_email.get(seed.coordinator_email),
            created_at=now_utc(),
        )
        courses_by_code[seed.code] = course_id

    return courses_by_code


def _ensure_events(
    connection, users_by_email: dict[str, int], courses_by_code: dict[str, int]
) -> dict[str, int]:
    """Cadastra os eventos que ainda não existem e devolve chave -> id."""
    events_by_key: dict[str, int] = {}
    existing_titles = {
        event.title: event.id
        for event in event_repository.list_events(connection, limit=1000, offset=0)
    }

    for seed in ALL_SEED_EVENTS:
        if seed.title in existing_titles:
            events_by_key[seed.key] = existing_titles[seed.title]
            continue

        start_at = now_utc() + timedelta(days=seed.days_from_now)
        event_id = event_repository.insert_event(
            connection,
            title=seed.title,
            description=seed.description,
            start_at=start_at,
            location=seed.location,
            capacity=seed.capacity,
            duration_hours=seed.duration_hours,
            responsible_id=users_by_email[seed.responsible_email],
            course_id=courses_by_code.get(seed.course_code or ""),
            created_at=now_utc(),
        )
        events_by_key[seed.key] = event_id

    return events_by_key


def _create_registrations(
    connection,
    users_by_email: dict[str, int],
    events_by_key: dict[str, int],
    users_by_course: dict[str, list[int]],
) -> tuple[int, int]:
    """Sorteia inscrições de forma reprodutível (sempre o mesmo resultado).

    Usamos random.Random(7) para que o resultado seja igual em toda máquina:
    é um exemplo de dados, não um sorteio de verdade.
    """
    sorter = random.Random(7)
    created = 0
    attended_marked = 0

    for seed in ALL_SEED_EVENTS:
        event_id = events_by_key[seed.key]
        event_finished = seed.days_from_now < 0

        # 1) alunos do próprio curso entram primeiro (mais realista)
        candidates = list(users_by_course.get(seed.course_code or "", []))
        # 2) depois alunos dos outros cursos
        others = [
            user_id
            for code, ids in users_by_course.items()
            if code != seed.course_code
            for user_id in ids
        ]
        candidates = candidates + others

        total = min(sorter.randint(4, 9), len(candidates), seed.capacity)
        for user_id in sorter.sample(candidates, total):
            if registration_repository.find_by_user_and_event(connection, user_id, event_id):
                continue
            registration_id = registration_repository.insert_registration(
                connection, user_id=user_id, event_id=event_id, created_at=now_utc()
            )
            created += 1

            if event_finished and sorter.random() < 0.85:
                # Nos eventos que já aconteceram quase todos compareceram.
                registration_repository.set_attendance(connection, registration_id, True)
                attended_marked += 1
            elif not event_finished and sorter.random() < 0.15:
                # Um ou outro cancelamento nos eventos futuros (respeitando 24h).
                registration_repository.cancel_registration(
                    connection, registration_id, now_utc()
                )

    return created, attended_marked


def _ensure_extended_catalog(
    connection,
    users_by_email: dict[str, int],
    courses_by_code: dict[str, int],
    events_by_key: dict[str, int],
) -> None:
    """Popula as relações avançadas do catálogo sem duplicar dados.

    A carga é idempotente: pode ser executada na inicialização ou depois de uma
    atualização do projeto sem criar linhas repetidas.
    """
    now = now_utc()
    now_iso = now.isoformat()

    departments = (
        ("TEC", "Tecnologia", "Cursos e projetos de tecnologia."),
        ("ADM", "Administração", "Gestão acadêmica e institucional."),
        ("PED", "Pedagogia", "Apoio pedagógico e formação docente."),
    )
    for code, name, description in departments:
        connection.execute(
            """INSERT OR IGNORE INTO academic_departments(code, name, description, created_at)
               VALUES (?, ?, ?, ?)""",
            (code, name, description, now_iso),
        )
    department_ids = {
        row["code"]: row["id"]
        for row in connection.execute("SELECT id, code FROM academic_departments")
    }
    connection.execute(
        "UPDATE users SET department_id = ? WHERE department_id IS NULL AND role = 'admin'",
        (department_ids["ADM"],),
    )
    connection.execute(
        "UPDATE users SET department_id = ? WHERE department_id IS NULL AND role IN ('professor', 'participante')",
        (department_ids["TEC"],),
    )
    connection.execute(
        "UPDATE courses SET department_id = ? WHERE department_id IS NULL",
        (department_ids["TEC"],),
    )

    connection.execute(
        "INSERT OR IGNORE INTO campuses(name, address, created_at) VALUES (?, ?, ?)",
        ("Campus Central", "Av. da Faculdade, 100 — Centro", now_iso),
    )
    connection.execute(
        "INSERT OR IGNORE INTO campuses(name, address, created_at) VALUES (?, ?, ?)",
        ("Campus Laboratórios", "Rua da Inovação, 45 — Bloco B", now_iso),
    )
    campus_ids = {
        row["name"]: row["id"]
        for row in connection.execute("SELECT id, name FROM campuses")
    }
    venues = (
        ("Campus Central", "A", "Auditório", "Auditório Principal", 250, 1),
        ("Campus Central", "A", "204", "Sala 204", 45, 1),
        ("Campus Laboratórios", "B", "L02", "Laboratório 02", 30, 1),
        ("Campus Laboratórios", "B", "L05", "Laboratório 05", 30, 1),
        ("Campus Laboratórios", "B", "R01", "Laboratório de Redes", 35, 1),
    )
    for campus, building, room, name, capacity, accessible in venues:
        connection.execute(
            """INSERT OR IGNORE INTO venues
               (campus_id, building, room, name, capacity, is_accessible, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (campus_ids[campus], building, room, name, capacity, accessible, now_iso),
        )
    venue_ids = {
        row["name"]: row["id"]
        for row in connection.execute("SELECT id, name FROM venues")
    }

    categories = (
        ("Palestra", "Conteúdo expositivo e convidados.", "#2563EB"),
        ("Workshop", "Atividade prática orientada.", "#7C3AED"),
        ("Minicurso", "Formação de curta duração.", "#059669"),
        ("Competição", "Desafios, maratonas e torneios.", "#EA580C"),
        ("Institucional", "Atividades gerais da faculdade.", "#475569"),
    )
    for name, description, color in categories:
        connection.execute(
            """INSERT OR IGNORE INTO event_categories(name, description, color)
               VALUES (?, ?, ?)""",
            (name, description, color),
        )
    category_ids = {
        row["name"]: row["id"]
        for row in connection.execute("SELECT id, name FROM event_categories")
    }
    category_by_key = {
        "semtec": "Institucional", "fastapi": "Workshop", "maratona": "Competição",
        "lgpd": "Palestra", "git": "Minicurso", "ml": "Workshop",
        "seginfo": "Palestra", "carreira": "Palestra",
    }
    for key, event_id in events_by_key.items():
        category = category_ids.get(category_by_key.get(key, "Palestra"))
        connection.execute(
            """UPDATE events
               SET category_id = ?,
                   status = COALESCE(status, 'publicado'),
                   registration_deadline = COALESCE(
                       registration_deadline,
                       datetime(start_at, '-1 day')
                   )
               WHERE id = ?""",
            (category, event_id),
        )

    tags = ("tecnologia", "carreira", "programação", "segurança", "dados", "prática", "inovação")
    for tag in tags:
        connection.execute(
            "INSERT OR IGNORE INTO event_tags(name, created_at) VALUES (?, ?)",
            (tag, now_iso),
        )
    tag_ids = {row["name"]: row["id"] for row in connection.execute("SELECT id, name FROM event_tags")}
    for index, (key, event_id) in enumerate(events_by_key.items()):
        selected = ["tecnologia", "prática"]
        if index % 2:
            selected.append("carreira")
        if "seg" in key or "lgpd" in key:
            selected.append("segurança")
        for tag in selected:
            connection.execute(
                "INSERT OR IGNORE INTO event_tag_links(event_id, tag_id) VALUES (?, ?)",
                (event_id, tag_ids[tag]),
            )

    # Cada evento ganha uma sessão inicial. Isso permite eventos futuros com
    # programação detalhada sem abandonar start_at/duration_hours da primeira versão.
    for key, event_id in events_by_key.items():
        event = connection.execute(
            "SELECT start_at, duration_hours, location FROM events WHERE id = ?", (event_id,)
        ).fetchone()
        if not event:
            continue
        from datetime import datetime, timezone
        starts = datetime.fromisoformat(event["start_at"])
        ends = starts + timedelta(hours=float(event["duration_hours"]))
        venue = venue_ids.get(event["location"])
        if venue is None:
            venue = venue_ids["Auditório Principal"] if "semtec" in key else venue_ids["Sala 204"]
        connection.execute(
            """INSERT OR IGNORE INTO event_sessions
               (event_id, venue_id, title, starts_at, ends_at, sequence_no)
               VALUES (?, ?, ?, ?, ?, 1)""",
            (event_id, venue, "Sessão principal", starts.isoformat(), ends.isoformat()),
        )
        connection.execute(
            """INSERT OR IGNORE INTO event_speakers
               (event_id, user_id, name, email, role, created_at)
               SELECT ?, id, name, email, 'Responsável', ? FROM users WHERE id =
               (SELECT responsible_id FROM events WHERE id = ?)""",
            (event_id, now_iso, event_id),
        )

    # Histórico, presença detalhada e certificado verificável.
    session_by_event = {
        row["event_id"]: row["id"]
        for row in connection.execute("SELECT id, event_id FROM event_sessions")
    }
    registrations = connection.execute(
        "SELECT id, user_id, event_id, status, attended FROM registrations"
    ).fetchall()
    for registration in registrations:
        connection.execute(
            """INSERT OR IGNORE INTO registration_history
               (registration_id, from_status, to_status, reason, changed_at)
               VALUES (?, NULL, ?, 'carga inicial', ?)""",
            (registration["id"], registration["status"], now_iso),
        )
        if registration["attended"]:
            connection.execute(
                """INSERT OR IGNORE INTO attendance_records
                   (registration_id, session_id, attended, check_in_at, created_at)
                   VALUES (?, ?, 1, ?, ?)""",
                (registration["id"], session_by_event.get(registration["event_id"]), now_iso, now_iso),
            )
            code = f"UNF-{registration['event_id']:03d}-{registration['user_id']:03d}"
            verification = hashlib.sha256(code.encode("utf-8")).hexdigest()
            duration = connection.execute(
                "SELECT duration_hours FROM events WHERE id = ?", (registration["event_id"],)
            ).fetchone()["duration_hours"]
            connection.execute(
                """INSERT OR IGNORE INTO certificates
                   (registration_id, certificate_code, workload_hours, issued_at, verification_hash)
                   VALUES (?, ?, ?, ?, ?)""",
                (registration["id"], code, duration, now_iso, verification),
            )

    # RBAC persistido, espelhando as permissões usadas pela camada Python.
    role_rows = {
        "participante": "Participante", "professor": "Professor", "admin": "Administrador"
    }
    for role, description in role_rows.items():
        connection.execute(
            "INSERT OR IGNORE INTO roles(name, description, is_system) VALUES (?, ?, 1)",
            (role, description),
        )
    # As permissões vêm da matriz do código (services/access_control.py),
    # assim o banco nunca fica diferente do que a API realmente aplica.
    from ..services.access_control import PERMISSION_DESCRIPTIONS, ROLE_PERMISSIONS

    for permission, description in PERMISSION_DESCRIPTIONS.items():
        connection.execute(
            "INSERT OR IGNORE INTO permissions(code, description) VALUES (?, ?)",
            (permission.value, description),
        )
    # Seed idempotente: refaz as associações para refletir a matriz atual.
    connection.execute("DELETE FROM role_permissions")
    for role, allowed in ROLE_PERMISSIONS.items():
        role_id = connection.execute("SELECT id FROM roles WHERE name = ?", (role,)).fetchone()["id"]
        for permission in allowed:
            permission_id = connection.execute(
                "SELECT id FROM permissions WHERE code = ?", (permission.value,)
            ).fetchone()["id"]
            connection.execute(
                "INSERT OR IGNORE INTO role_permissions(role_id, permission_id) VALUES (?, ?)",
                (role_id, permission_id),
            )

    # Dados operacionais que demonstram os fluxos além do CRUD básico.
    admin_id = users_by_email["victor.araujo@faculdade.edu"]
    connection.execute(
        """INSERT OR IGNORE INTO notifications
           (user_id, type, title, message, reference_type, created_at)
           VALUES (?, 'sistema', 'Bem-vindo ao UniFácil',
                   'Seu perfil acadêmico está pronto para receber inscrições e certificados.',
                   'onboarding', ?)""",
        (admin_id, now_iso),
    )
    for email in ("ana.ribeiro@aluno.faculdade.edu", "bruno.ferreira@aluno.faculdade.edu"):
        connection.execute(
            """INSERT OR IGNORE INTO notifications
               (user_id, type, title, message, reference_type, created_at)
               VALUES (?, 'evento', 'Novos eventos disponíveis',
                       'Confira a agenda acadêmica e participe das próximas atividades.',
                       'agenda', ?)""",
            (users_by_email[email], now_iso),
        )

    # Duas relações de pré-requisito para a área de cursos.
    if "BD" in courses_by_code and "ADS" in courses_by_code:
        connection.execute(
            "INSERT OR IGNORE INTO course_prerequisites(course_id, prerequisite_id, minimum_grade) VALUES (?, ?, 6.0)",
            (courses_by_code["BD"], courses_by_code["ADS"]),
        )
    if "ES" in courses_by_code and "ADS" in courses_by_code:
        connection.execute(
            "INSERT OR IGNORE INTO course_prerequisites(course_id, prerequisite_id, minimum_grade) VALUES (?, ?, 6.0)",
            (courses_by_code["ES"], courses_by_code["ADS"]),
        )

    # Uma pequena fila de espera realista para demonstrar o caso de capacidade.
    future_event = events_by_key.get("git")
    if future_event is not None:
        connection.execute(
            """INSERT OR IGNORE INTO waitlist_entries
               (event_id, user_id, position, status, created_at)
               VALUES (?, ?, 1, 'aguardando', ?)""",
            (future_event, users_by_email["camila.rocha@aluno.faculdade.edu"], now_iso),
        )

    # Feedback somente para usuários com presença confirmada.
    attended_rows = connection.execute(
        "SELECT event_id, user_id FROM registrations WHERE attended = 1 ORDER BY id LIMIT 12"
    ).fetchall()
    for index, row in enumerate(attended_rows):
        connection.execute(
            """INSERT OR IGNORE INTO event_feedback
               (event_id, user_id, rating, comment, is_public, created_at)
               VALUES (?, ?, ?, ?, 1, ?)""",
            (
                row["event_id"],
                row["user_id"],
                4 if index % 3 else 5,
                "Atividade bem organizada e útil para a formação.",
                now_iso,
            ),
        )


def populate_database(*, force: bool = False) -> dict[str, int]:
    """Cria as tabelas e insere os dados de exemplo.

    A operação pode ser repetida: o que já existe é mantido e só o que falta é
    inserido. Com force=True o banco é limpo antes.
    """
    init_db()

    if force:
        clear_database()

    with transaction(immediate=True) as connection:

        users_by_email = _ensure_users(connection, {})
        courses_by_code = _ensure_courses(connection, users_by_email)

        # Segunda passada: agora os cursos existem, então vinculamos os alunos.
        for seed in ALL_SEED_USERS:
            course_id = courses_by_code.get(seed.course_code or "")
            if seed.course_code and course_id is not None:
                connection.execute(
                    "UPDATE users SET course_id = ? WHERE id = ? AND course_id IS NULL",
                    (course_id, users_by_email[seed.email]),
                )

        users_by_course: dict[str, list[int]] = {}
        for seed in ALL_SEED_USERS:
            if seed.course_code:
                users_by_course.setdefault(seed.course_code, []).append(
                    users_by_email[seed.email]
                )

        events_by_key = _ensure_events(connection, users_by_email, courses_by_code)
        created, attended_marked = _create_registrations(
            connection, users_by_email, events_by_key, users_by_course
        )
        _ensure_extended_catalog(connection, users_by_email, courses_by_code, events_by_key)

        summary = {
            "usuarios": user_repository.count_users(connection),
            "cursos": course_repository.count_courses(connection),
            "eventos": event_repository.count_events(connection),
            "inscricoes_criadas_agora": created,
            "presencas_confirmadas_agora": attended_marked,
        }

    return summary


def show_credentials() -> None:
    """Imprime a lista de logins para facilitar o teste no Swagger."""
    print("\nUsuários criados (e-mail / senha / perfil):")
    print("-" * 74)
    for seed in ALL_SEED_USERS:
        print(f"  {seed.email:<44} {seed.password:<10} {seed.role}")
    print("-" * 74)
    print("Dica: no Swagger, faça POST /api/v1/auth/login e use o token em Authorize.\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="Popula o banco com dados de exemplo.")
    parser.add_argument(
        "--recriar",
        action="store_true",
        help="apaga os dados atuais antes de popular novamente",
    )
    parser.add_argument(
        "--silencioso", action="store_true", help="não mostra a lista de usuários"
    )
    args = parser.parse_args()

    print(f"Banco: {settings.database_path}")
    summary = populate_database(force=args.recriar)
    print("Dados de exemplo prontos:")
    for key, value in summary.items():
        print(f"  {key}: {value}")

    if not args.silencioso:
        show_credentials()


if __name__ == "__main__":
    main()
