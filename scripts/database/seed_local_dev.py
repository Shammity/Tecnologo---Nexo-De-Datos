"""Populate an empty local PostgreSQL database with synthetic development data."""

from __future__ import annotations

import argparse
from datetime import date, datetime, time, timedelta
import os
from pathlib import Path
import random
import sys

import bcrypt
import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb


PROJECT_ROOT = Path(__file__).resolve().parents[2]
ENV_FILE = PROJECT_ROOT / ".env"
EXPECTED_DATABASE = "anexo_de_datos"
SEED_NAME = "local-development-fixtures-v1"
ADMIN_EMAIL_ENV = "DEV_SEED_ADMIN_EMAIL"
PASSWORD_ENV = "DEV_SEED_PASSWORD"
STUDENT_COUNT = 2000
TEACHER_COUNT = 66
ACTIVITIES_PER_PERIOD = 2
SCHOOL_DAYS_PER_PERIOD = 10
OBSERVATION_COUNT = 250

ROLES = (
    (1, "server_admin", "Administrador local de desarrollo"),
    (2, "rector", "Rol institucional sintético"),
    (3, "coordinador", "Rol de coordinación sintético"),
    (4, "Profesor", "Docente sintético"),
)
SUBJECTS = (
    ("Matemáticas", "MAT", 5),
    ("Lengua Castellana", "LEN", 5),
    ("Ciencias Naturales", "CIE", 4),
    ("Ciencias Sociales", "SOC", 4),
    ("Inglés", "ING", 3),
    ("Educación Física", "EDF", 2),
)
DAYS = ("Lunes", "Martes", "Miércoles", "Jueves", "Viernes")
GROUP_LETTERS = ("A", "B", "C", "D")
EMPTY_CHECK_EXCLUSIONS = {"_proyecto_schema_initialized", "_local_dev_seed_runs"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Seed an empty localhost development database with synthetic records."
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Write the fixtures. Without this flag the command only previews the plan.",
    )
    return parser.parse_args()


def load_config() -> dict[str, object]:
    load_dotenv(ENV_FILE)
    host = os.getenv("DB_HOST") or os.getenv("POSTGRES_HOST") or "localhost"
    port = int(os.getenv("DB_PORT") or os.getenv("POSTGRES_PORT") or "5432")
    database = os.getenv("DB_NAME") or os.getenv("POSTGRES_DB") or EXPECTED_DATABASE
    username = os.getenv("DB_USER") or os.getenv("POSTGRES_USER") or "docstry_app"
    password = os.getenv("DB_PASSWORD") or os.getenv("POSTGRES_PASSWORD")
    admin_email = os.getenv(ADMIN_EMAIL_ENV, "").strip()
    fixture_password = os.getenv(PASSWORD_ENV, "")

    if host.casefold() not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("El generador solo permite conectarse a un host local.")
    if database != EXPECTED_DATABASE:
        raise ValueError(f"El generador solo permite la base local {EXPECTED_DATABASE}.")
    if not password:
        raise ValueError("Configura DB_PASSWORD o POSTGRES_PASSWORD en el archivo .env local.")
    if not admin_email:
        raise ValueError(f"Configura {ADMIN_EMAIL_ENV} en el archivo .env local.")
    if not fixture_password:
        raise ValueError(f"Configura {PASSWORD_ENV} en el archivo .env local.")

    return {
        "host": host,
        "port": port,
        "dbname": database,
        "user": username,
        "password": password,
        "connect_timeout": 5,
        "admin_email": admin_email,
        "fixture_password": fixture_password,
    }


def period_ranges(year: int) -> list[tuple[int, str, date, date, str]]:
    starts = (date(year, 1, 1), date(year, 4, 1), date(year, 7, 1), date(year, 10, 1))
    ends = (date(year, 3, 31), date(year, 6, 30), date(year, 9, 30), date(year, 12, 31))
    today = date.today()
    result = []
    for number, (start, end) in enumerate(zip(starts, ends), start=1):
        state = "Abierto" if start <= today <= end else "Cerrado"
        result.append((number, f"Período {number} - {year}", start, end, state))
    return result


def school_days(start: date, count: int) -> list[date]:
    result = []
    current = start
    while len(result) < count:
        if current.weekday() < 5:
            result.append(current)
        current += timedelta(days=1)
    return result


def batched(rows: list[tuple], size: int = 1000):
    for offset in range(0, len(rows), size):
        yield rows[offset : offset + size]


def insert_id(cursor, statement: str, values: tuple) -> int:
    cursor.execute(statement, values)
    row = cursor.fetchone()
    return next(iter(row.values())) if isinstance(row, dict) else row[0]


def ensure_empty_database(cursor) -> None:
    cursor.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'public' AND table_type = 'BASE TABLE'
        ORDER BY table_name
        """
    )
    tables = [
        row["table_name"]
        for row in cursor.fetchall()
        if row["table_name"] not in EMPTY_CHECK_EXCLUSIONS
    ]
    populated = []
    for table in tables:
        cursor.execute(
            psycopg.sql.SQL("SELECT count(*) FROM {}.{}").format(
                psycopg.sql.Identifier("public"),
                psycopg.sql.Identifier(table),
            )
        )
        count = cursor.fetchone()["count"]
        if count:
            populated.append((table, count))
    if populated:
        summary = ", ".join(f"{table}={count}" for table, count in populated[:8])
        raise RuntimeError(
            "La base no está vacía; no se modificó ningún dato. "
            f"Primeras tablas con registros: {summary}"
        )


def create_roles(cursor) -> None:
    cursor.executemany(
        """
        INSERT INTO roles (id_rol, nombre_rol, descripcion, permisos)
        VALUES (%s, %s, %s, %s)
        """,
        [(role_id, name, description, Jsonb({})) for role_id, name, description in ROLES],
    )
    cursor.execute(
        """
        SELECT setval(
            pg_get_serial_sequence('public.roles', 'id_rol'),
            (SELECT max(id_rol) FROM public.roles),
            TRUE
        )
        """
    )


def create_users(cursor, admin_email: str, fixture_password: str) -> dict[str, int]:
    password_hashes = {}
    admin_hash = bcrypt.hashpw(
        fixture_password.encode("utf-8"), bcrypt.gensalt()
    ).decode("ascii")
    cursor.execute(
        """
        INSERT INTO usuarios
            (documento, nombre, apellido, correo, contrasena_hash, id_rol, is_activo)
        VALUES (%s, %s, %s, %s, %s, 1, TRUE)
        """,
        ("DEV-ADMIN-0001", "Administrador", "Local", admin_email, admin_hash),
    )

    for teacher_number in range(1, TEACHER_COUNT + 1):
        email = f"docente.{teacher_number:03d}@example.test"
        password_hashes[email] = bcrypt.hashpw(
            fixture_password.encode("utf-8"), bcrypt.gensalt()
        ).decode("ascii")

    cursor.executemany(
        """
        INSERT INTO usuarios
            (documento, nombre, apellido, correo, contrasena_hash, id_rol, is_activo)
        VALUES (%s, %s, %s, %s, %s, 4, TRUE)
        """,
        [
            (
                f"DEV-DOC-{number:04d}",
                f"Docente {number:03d}",
                "Prueba",
                f"docente.{number:03d}@example.test",
                password_hashes[f"docente.{number:03d}@example.test"],
            )
            for number in range(1, TEACHER_COUNT + 1)
        ],
    )

    cursor.execute(
        """
        SELECT id_usuario, correo
        FROM usuarios
        WHERE correo = %s OR correo LIKE 'docente.%%@example.test'
        """,
        (admin_email,),
    )
    return {row["correo"]: row["id_usuario"] for row in cursor.fetchall()}


def seed_database(connection, admin_email: str, fixture_password: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    randomizer = random.Random(2026)
    year = date.today().year

    with connection.transaction():
        with connection.cursor(row_factory=dict_row) as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (SEED_NAME,))
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS public._local_dev_seed_runs (
                    seed_name text PRIMARY KEY,
                    created_at timestamp without time zone NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    fixture_counts jsonb NOT NULL
                )
                """
            )
            cursor.execute(
                "SELECT 1 FROM public._local_dev_seed_runs WHERE seed_name = %s",
                (SEED_NAME,),
            )
            if cursor.fetchone():
                print("Los datos sintéticos ya fueron creados; no se insertó nada.")
                return {}

            ensure_empty_database(cursor)
            create_roles(cursor)
            counts["roles"] = len(ROLES)

            level_ids = {}
            for name, description in (
                ("Primaria", "Nivel sintético para pruebas"),
                ("Secundaria", "Nivel sintético para pruebas"),
                ("Media", "Nivel sintético para pruebas"),
            ):
                level_ids[name] = insert_id(
                    cursor,
                    "INSERT INTO niveles (nombre_nivel, descripcion) VALUES (%s, %s) RETURNING id_nivel",
                    (name, description),
                )
            counts["niveles"] = len(level_ids)

            grade_ids = {}
            for grade in range(1, 12):
                level = "Primaria" if grade <= 5 else "Secundaria" if grade <= 9 else "Media"
                grade_ids[grade] = insert_id(
                    cursor,
                    """
                    INSERT INTO grados (numero_grado, id_nivel, nombre_grado)
                    VALUES (%s, %s, %s) RETURNING id_grado
                    """,
                    (grade, level_ids[level], f"Grado {grade}"),
                )
            counts["grados"] = len(grade_ids)

            group_ids = {}
            for grade in range(1, 12):
                for letter in GROUP_LETTERS:
                    group_ids[(grade, letter)] = insert_id(
                        cursor,
                        """
                        INSERT INTO grupos (codigo_grupo, id_grado, capacidad_maxima)
                        VALUES (%s, %s, 50) RETURNING id_grupo
                        """,
                        (f"G{grade}-{letter}", grade_ids[grade]),
                    )
            counts["grupos"] = len(group_ids)

            subject_ids = {}
            for name, code, hours in SUBJECTS:
                subject_ids[code] = insert_id(
                    cursor,
                    """
                    INSERT INTO materias (nombre_materia, codigo_materia, intensidad_horaria, descripcion)
                    VALUES (%s, %s, %s, %s) RETURNING id_materia
                    """,
                    (name, code, hours, "Asignatura sintética de desarrollo"),
                )
            counts["materias"] = len(subject_ids)

            period_ids = {}
            for number, name, start, end, state in period_ranges(year):
                period_ids[number] = insert_id(
                    cursor,
                    """
                    INSERT INTO periodos
                        (numero_periodo, nombre_periodo, fecha_inicio, fecha_fin, estado, porcentaje)
                    VALUES (%s, %s, %s, %s, %s, 25.00)
                    RETURNING id_periodo
                    """,
                    (number, name, start, end, state),
                )
            counts["periodos"] = len(period_ids)

            user_ids = create_users(cursor, admin_email, fixture_password)
            counts["usuarios"] = len(user_ids)
            admin_id = user_ids[admin_email]

            student_rows = []
            group_order = list(group_ids)
            for number in range(1, STUDENT_COUNT + 1):
                grade, letter = group_order[(number - 1) % len(group_order)]
                group_id = group_ids[(grade, letter)]
                birth_year = year - (6 + grade)
                birth_month = (number % 12) + 1
                birth_day = (number % 27) + 1
                student_rows.append(
                    (
                        f"DEV-STU-{number:04d}",
                        f"Estudiante {number:04d}",
                        "Prueba",
                        date(birth_year, birth_month, birth_day),
                        ("F", "M")[number % 2],
                        group_id,
                        f"Acudiente ficticio {number:04d}",
                        "0000000000",
                        f"estudiante.{number:04d}@example.test",
                        f"Dirección de prueba {number:04d}",
                        "Activo",
                    )
                )
            for batch in batched(student_rows):
                cursor.executemany(
                    """
                    INSERT INTO estudiantes
                        (documento, nombre, apellido, fecha_nacimiento, genero, id_grupo,
                         acudiente_nombre, acudiente_telefono, correo, direccion, estado)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch,
                )
            counts["estudiantes"] = len(student_rows)

            cursor.execute(
                """
                SELECT id_estudiante, id_grupo
                FROM estudiantes
                WHERE documento LIKE 'DEV-STU-%%'
                ORDER BY documento
                """
            )
            students_by_group: dict[int, list[int]] = {}
            student_group_by_id = {}
            for row in cursor.fetchall():
                students_by_group.setdefault(row["id_grupo"], []).append(row["id_estudiante"])
                student_group_by_id[row["id_estudiante"]] = row["id_grupo"]

            teacher_ids = {}
            for grade in range(1, 12):
                for subject_number, (_, subject_code, _) in enumerate(SUBJECTS, start=1):
                    teacher_number = (grade - 1) * len(SUBJECTS) + subject_number
                    teacher_ids[(grade, subject_code)] = user_ids[
                        f"docente.{teacher_number:03d}@example.test"
                    ]

            assignment_ids = {}
            for grade in range(1, 12):
                for letter_index, letter in enumerate(GROUP_LETTERS):
                    group_id = group_ids[(grade, letter)]
                    for subject_number, (_, subject_code, _) in enumerate(SUBJECTS):
                        assignment_id = insert_id(
                            cursor,
                            """
                            INSERT INTO asignaciones_docente
                                (id_usuario, id_materia, id_grado, id_grupo, "año_lectivo", estado)
                            VALUES (%s, %s, %s, %s, %s, 'Activa')
                            RETURNING id_asignacion
                            """,
                            (
                                teacher_ids[(grade, subject_code)],
                                subject_ids[subject_code],
                                grade_ids[grade],
                                group_id,
                                year,
                            ),
                        )
                        assignment_ids[(grade, letter, subject_code)] = assignment_id
                        period_index = subject_number - 1
                        day = DAYS[period_index % len(DAYS)]
                        start_hour = (
                            7 + letter_index + period_index // len(DAYS)
                        )
                        start_time = time(start_hour, 0)
                        end_time = time(start_hour, 50)
                        cursor.execute(
                            """
                            INSERT INTO horarios
                                (id_asignacion, id_grupo, dia_semana, hora_inicio,
                                 hora_fin, numero_bloque, aula, observaciones)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                            """,
                            (
                                assignment_id,
                                group_id,
                                day,
                                start_time,
                                end_time,
                                letter_index + 1,
                                f"Aula {grade:02d}-{letter}",
                                "Horario sintético de desarrollo",
                            ),
                        )
            counts["asignaciones_docente"] = len(assignment_ids)
            counts["horarios"] = len(assignment_ids)
            cursor.execute(
                """
                SELECT count(*) AS conflict_count
                FROM horarios first_schedule
                JOIN horarios second_schedule
                  ON first_schedule.id_horario < second_schedule.id_horario
                 AND first_schedule.id_grupo = second_schedule.id_grupo
                 AND first_schedule.dia_semana = second_schedule.dia_semana
                 AND first_schedule.hora_inicio < second_schedule.hora_fin
                 AND first_schedule.hora_fin > second_schedule.hora_inicio
                """
            )
            group_conflicts = cursor.fetchone()["conflict_count"]
            cursor.execute(
                """
                SELECT count(*) AS conflict_count
                FROM horarios first_schedule
                JOIN asignaciones_docente first_assignment
                  ON first_assignment.id_asignacion = first_schedule.id_asignacion
                JOIN horarios second_schedule
                  ON first_schedule.id_horario < second_schedule.id_horario
                 AND first_schedule.dia_semana = second_schedule.dia_semana
                 AND first_schedule.hora_inicio < second_schedule.hora_fin
                 AND first_schedule.hora_fin > second_schedule.hora_inicio
                JOIN asignaciones_docente second_assignment
                  ON second_assignment.id_asignacion = second_schedule.id_asignacion
                 AND first_assignment.id_usuario = second_assignment.id_usuario
                """
            )
            teacher_conflicts = cursor.fetchone()["conflict_count"]
            if group_conflicts or teacher_conflicts:
                raise RuntimeError(
                    "Generated schedules contain overlaps "
                    f"(groups: {group_conflicts}, teachers: {teacher_conflicts})."
                )

            activity_rows = []
            for grade in range(1, 12):
                for letter in GROUP_LETTERS:
                    group_id = group_ids[(grade, letter)]
                    for _, subject_code, _ in SUBJECTS:
                        assignment_id = assignment_ids[(grade, letter, subject_code)]
                        teacher_id = teacher_ids[(grade, subject_code)]
                        subject_id = subject_ids[subject_code]
                        for period_number, period_id in period_ids.items():
                            period = period_ranges(year)[period_number - 1]
                            period_start, period_end = period[2], period[3]
                            for activity_number in range(1, ACTIVITIES_PER_PERIOD + 1):
                                activity_date = period_start + timedelta(days=7 * activity_number)
                                if activity_date > period_end:
                                    activity_date = period_end - timedelta(days=1)
                                activity_id = insert_id(
                                    cursor,
                                    """
                                    INSERT INTO actividades
                                        (id_usuario, id_grupo, id_materia, nombre_actividad,
                                         descripcion, tipo_actividad, fecha_creacion,
                                         fecha_vencimiento, puntaje_maximo, ponderacion, estado)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 100, 50, 'Abierta')
                                    RETURNING id_actividad
                                    """,
                                    (
                                        teacher_id,
                                        group_id,
                                        subject_id,
                                        f"Evaluación {activity_number} - {subject_code} P{period_number}",
                                        "Actividad sintética para pruebas locales.",
                                        "Tarea" if activity_number == 1 else "Evaluación",
                                        datetime.combine(activity_date, time(9, 0)),
                                        datetime.combine(activity_date + timedelta(days=3), time(23, 59)),
                                    ),
                                )
                                cursor.execute(
                                    """
                                    INSERT INTO actividades_periodo (id_actividad, id_periodo)
                                    VALUES (%s, %s)
                                    """,
                                    (activity_id, period_id),
                                )
                                activity_rows.append(
                                    (activity_id, group_id, subject_id, period_id, activity_date)
                                )
            counts["actividades"] = len(activity_rows)
            counts["actividades_periodo"] = len(activity_rows)

            note_rows = []
            for activity_id, group_id, subject_id, period_id, grade_date in activity_rows:
                for student_id in students_by_group[group_id]:
                    score = randomizer.randint(45, 100)
                    note_rows.append(
                        (
                            student_id,
                            activity_id,
                            subject_id,
                            period_id,
                            score,
                            score,
                            f"{score:.2f}",
                            "Nota sintética de prueba",
                            datetime.combine(grade_date, time(14, 0)),
                        )
                    )
            for batch in batched(note_rows):
                cursor.executemany(
                    """
                    INSERT INTO notas
                        (id_estudiante, id_actividad, id_materia, id_periodo,
                         puntaje_obtenido, porcentaje, calificacion,
                         observaciones, fecha_calificacion)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch,
                )
            counts["notas"] = len(note_rows)

            attendance_rows = []
            attendance_stats: dict[tuple[int, int], tuple[int, int, int]] = {}
            for period_number, period_id in period_ids.items():
                period_start = period_ranges(year)[period_number - 1][2]
                dates = school_days(period_start, SCHOOL_DAYS_PER_PERIOD)
                for student_id in student_group_by_id:
                    present = absent = late = 0
                    for attendance_date in dates:
                        roll = randomizer.randint(1, 100)
                        state = "Presente" if roll <= 93 else "Ausente" if roll <= 98 else "Tardanza"
                        present += state == "Presente"
                        absent += state == "Ausente"
                        late += state == "Tardanza"
                        attendance_rows.append(
                            (
                                student_id,
                                student_group_by_id[student_id],
                                period_id,
                                attendance_date,
                                "Día",
                                state,
                                "Registro sintético para prueba" if state != "Presente" else None,
                            )
                        )
                    attendance_stats[(student_id, period_number)] = (present, absent, late)
            for batch in batched(attendance_rows):
                cursor.executemany(
                    """
                    INSERT INTO asistencia
                        (id_estudiante, id_grupo, id_periodo, fecha_asistencia,
                         tipo_registro, estado, observaciones)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch,
                )
            counts["asistencia"] = len(attendance_rows)

            summary_rows = []
            report_rows = []
            first_subject_by_grade = {}
            for grade in range(1, 12):
                first_subject_by_grade[grade] = subject_ids[SUBJECTS[0][1]]
            student_grade_by_id = {}
            for grade in range(1, 12):
                for letter in GROUP_LETTERS:
                    group_id = group_ids[(grade, letter)]
                    for student_id in students_by_group[group_id]:
                        student_grade_by_id[student_id] = grade

            for student_id, group_id in student_group_by_id.items():
                grade = student_grade_by_id[student_id]
                for period_number, period_id in period_ids.items():
                    present, absent, late = attendance_stats[(student_id, period_number)]
                    percentage = round(present / SCHOOL_DAYS_PER_PERIOD * 100, 2)
                    state = (
                        "excelente" if percentage >= 95 else
                        "bueno" if percentage >= 85 else
                        "regular" if percentage >= 75 else
                        "deficiente" if percentage >= 60 else "critico"
                    )
                    for _, subject_code, _ in SUBJECTS:
                        summary_rows.append(
                            (
                                student_id,
                                subject_ids[subject_code],
                                period_id,
                                present,
                                absent,
                                late,
                                0,
                                SCHOOL_DAYS_PER_PERIOD,
                                percentage,
                                state,
                            )
                        )
                    if absent:
                        missed_percentage = round(absent / SCHOOL_DAYS_PER_PERIOD * 100, 2)
                        report_rows.append(
                            (
                                student_id,
                                first_subject_by_grade[grade],
                                period_id,
                                absent,
                                absent,
                                0,
                                missed_percentage,
                                missed_percentage > 20,
                                "Pendiente",
                                "Reporte sintético para pruebas locales.",
                                datetime.combine(date(year, 12, 1), time(9, 0)),
                            )
                        )
            for batch in batched(summary_rows):
                cursor.executemany(
                    """
                    INSERT INTO asistencias_por_periodo
                        (id_estudiante, id_materia, id_periodo, total_presencias,
                         total_ausencias, total_tardios, total_no_registrados,
                         total_clases_programadas, porcentaje_asistencia, estado_asistencia)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch,
                )
            counts["asistencias_por_periodo"] = len(summary_rows)

            for batch in batched(report_rows):
                cursor.executemany(
                    """
                    INSERT INTO reportes_inasistencias
                        (id_estudiante, id_materia, id_periodo, total_inasistencias,
                         inasistencias_sin_justificar, inasistencias_justificadas,
                         porcentaje_inasistencia, es_critica, estado_reporte,
                         acciones_tomadas, fecha_reporte)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch,
                )
            counts["reportes_inasistencias"] = len(report_rows)

            observation_rows = []
            for number in range(1, OBSERVATION_COUNT + 1):
                student_id = randomizer.choice(list(student_group_by_id))
                group_id = student_group_by_id[student_id]
                grade = student_grade_by_id[student_id]
                subject_code = randomizer.choice(SUBJECTS)[1]
                teacher_id = teacher_ids[(grade, subject_code)]
                observation_date = date(year, randomizer.randint(1, 11), randomizer.randint(1, 27))
                observation_rows.append(
                    (
                        student_id,
                        teacher_id,
                        "Neutra",
                        "Registro sintético para probar el seguimiento académico.",
                        datetime.combine(observation_date, time(10, 0)),
                        "Seguimiento académico",
                        "Mantener comunicación académica de prueba.",
                        "TIPO_1",
                        "Abierto",
                        "Revisar el progreso en la próxima actividad de prueba.",
                        "Seguimiento sintético sin datos personales reales.",
                        observation_date + timedelta(days=7),
                        False,
                        f"DEV-OBS-{number:04d}",
                    )
                )
            for batch in batched(observation_rows):
                cursor.executemany(
                    """
                    INSERT INTO observador
                        (id_estudiante, id_usuario, tipo_observacion, descripcion,
                         fecha_observacion, categoria, compromiso, protocolo_tipo,
                         estado_caso, medidas_inmediatas, seguimiento,
                         fecha_seguimiento, acudiente_notificado, numero_radicado)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    batch,
                )
            counts["observador"] = len(observation_rows)

            announcement_rows = [
                (
                    admin_id,
                    f"Comunicado de prueba {number:02d}",
                    "Contenido sintético para verificar el módulo de comunicados.",
                    "Información",
                    "Todos",
                    "Media",
                    datetime.combine(date(year, min(number, 12), 1), time(8, 0)),
                    True,
                )
                for number in range(1, 11)
            ]
            cursor.executemany(
                """
                INSERT INTO comunicados_rectoria
                    (id_usuario, titulo, contenido, tipo_comunicado,
                     audiencia, prioridad, fecha_publicacion, activo)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                announcement_rows,
            )
            counts["comunicados_rectoria"] = len(announcement_rows)

            cursor.execute(
                """
                INSERT INTO public._local_dev_seed_runs (seed_name, fixture_counts)
                VALUES (%s, %s)
                """,
                (SEED_NAME, Jsonb(counts)),
            )

    return counts


def main() -> int:
    args = parse_args()
    try:
        config = load_config()
        admin_email = str(config.pop("admin_email"))
        fixture_password = str(config.pop("fixture_password"))
        print(
            f"Target: {config['host']}:{config['port']}/{config['dbname']}; "
            f"synthetic students: {STUDENT_COUNT}; synthetic teachers: {TEACHER_COUNT}."
        )
        if not args.apply:
            print("Dry run only. Re-run with --apply to populate the empty local database.")
            return 0

        with psycopg.connect(**config, row_factory=dict_row) as connection:
            counts = seed_database(connection, admin_email, fixture_password)
        if counts:
            print("Development seed completed:")
            for table, count in counts.items():
                print(f"  {table}: {count}")
            print(f"Admin account created for {admin_email}; no email was sent.")
            print(f"Fixture account password is read from {PASSWORD_ENV} in the local .env.")
        return 0
    except (OSError, ValueError, psycopg.Error, RuntimeError) as error:
        print(f"Development seed failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
