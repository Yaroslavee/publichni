"""Операции с карточками абитуриентов и заявлениями на поступление."""

from datetime import datetime
import sqlite3

ALLOWED_STATUSES = ("Подано", "Проверено", "Зачислено", "Отклонено")


def validate_date(date_str: str) -> str:
    """Проверяет дату рождения в формате ГГГГ-ММ-ДД."""
    value = date_str.strip()
    datetime.strptime(value, "%Y-%m-%d")
    return value


def validate_scores(ege_1: int, ege_2: int, ege_3: int, achievements: int) -> int:
    """Проверяет диапазоны баллов и возвращает конкурсную сумму."""
    for name, score in (("ЕГЭ 1", ege_1), ("ЕГЭ 2", ege_2), ("ЕГЭ 3", ege_3)):
        if not (0 <= score <= 100):
            raise ValueError(f"Балл «{name}» должен быть от 0 до 100.")
    if not (0 <= achievements <= 10):
        raise ValueError("Баллы за индивидуальные достижения должны быть от 0 до 10.")
    return ege_1 + ege_2 + ege_3 + achievements


def add_applicant(
    conn: sqlite3.Connection,
    full_name: str,
    birth_date: str,
    doc_number: str,
    ege_1: int,
    ege_2: int,
    ege_3: int,
    achievements: int = 0,
    phone: str = "",
    email: str = "",
) -> int:
    """Добавляет нового абитуриента и возвращает его идентификатор."""
    name = full_name.strip()
    if len(name.split()) < 2:
        raise ValueError("Укажите как минимум фамилию и имя абитуриента.")
    checked_date = validate_date(birth_date)
    validate_scores(ege_1, ege_2, ege_3, achievements)
    doc = doc_number.strip()
    if not doc:
        raise ValueError("Номер документа не может быть пустым.")
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        """
        INSERT INTO applicants (
            full_name, birth_date, doc_number, phone, email,
            ege_1, ege_2, ege_3, achievements, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (name, checked_date, doc, phone.strip(), email.strip(), ege_1, ege_2, ege_3, achievements, now),
    )
    conn.commit()
    return int(cur.lastrowid)


def list_applicants(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Возвращает список всех абитуриентов с суммой баллов."""
    return conn.execute(
        """
        SELECT id, full_name, birth_date, doc_number,
               ege_1, ege_2, ege_3, achievements,
               (ege_1 + ege_2 + ege_3 + achievements) AS total_score
        FROM applicants
        ORDER BY full_name
        """
    ).fetchall()


def find_applicants(conn: sqlite3.Connection, query: str) -> list[sqlite3.Row]:
    """Ищет абитуриентов по части ФИО или номера документа."""
    pattern = f"%{query.strip()}%"
    return conn.execute(
        """
        SELECT id, full_name, birth_date, doc_number, phone, email,
               ege_1, ege_2, ege_3, achievements,
               (ege_1 + ege_2 + ege_3 + achievements) AS total_score
        FROM applicants
        WHERE full_name LIKE ? OR doc_number LIKE ?
        ORDER BY full_name
        """,
        (pattern, pattern),
    ).fetchall()


def create_application(
    conn: sqlite3.Connection,
    applicant_id: int,
    specialty_id: int,
    priority: int = 1,
) -> int:
    """Регистрирует заявление абитуриента на указанное направление."""
    if not (1 <= priority <= 5):
        raise ValueError("Приоритет должен быть числом от 1 до 5.")
    row = conn.execute(
        "SELECT ege_1, ege_2, ege_3, achievements FROM applicants WHERE id = ?",
        (applicant_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Абитуриент с ID={applicant_id} не найден.")
    spec = conn.execute(
        "SELECT id FROM specialties WHERE id = ?",
        (specialty_id,),
    ).fetchone()
    if spec is None:
        raise ValueError(f"Направление с ID={specialty_id} не найдено.")
    total = int(row["ege_1"] + row["ege_2"] + row["ege_3"] + row["achievements"])
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        """
        INSERT INTO applications (applicant_id, specialty_id, priority, status, total_score, submitted_at)
        VALUES (?, ?, ?, 'Подано', ?, ?)
        """,
        (applicant_id, specialty_id, priority, total, now),
    )
    conn.commit()
    return int(cur.lastrowid)


def update_application_status(
    conn: sqlite3.Connection,
    application_id: int,
    new_status: str,
) -> None:
    """Изменяет статус заявления после проверки или решения комиссии."""
    if new_status not in ALLOWED_STATUSES:
        allowed = ", ".join(ALLOWED_STATUSES)
        raise ValueError(f"Недопустимый статус. Разрешены: {allowed}.")
    cur = conn.execute(
        "UPDATE applications SET status = ? WHERE id = ?",
        (new_status, application_id),
    )
    if cur.rowcount == 0:
        raise ValueError(f"Заявление с ID={application_id} не найдено.")
    conn.commit()


def delete_applicant(conn: sqlite3.Connection, applicant_id: int) -> None:
    """Удаляет карточку абитуриента (связанные заявления удаляются каскадно)."""
    cur = conn.execute("DELETE FROM applicants WHERE id = ?", (applicant_id,))
    if cur.rowcount == 0:
        raise ValueError(f"Абитуриент с ID={applicant_id} не найден.")
    conn.commit()
