"""Подключение к базе данных SQLite и инициализация таблиц."""

from pathlib import Path
import sqlite3

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DEFAULT_DB_PATH = DATA_DIR / "abiturient.db"
SCHEMA_PATH = BASE_DIR / "design" / "db_schema.sql"

DEFAULT_SPECIALTIES = [
    ("09.03.03", "Прикладная информатика", "Очная", 25, 195),
    ("09.03.01", "Информатика и вычислительная техника", "Очная", 20, 200),
    ("09.03.02", "Информационные системы и технологии", "Очно-заочная", 15, 175),
    ("38.03.05", "Бизнес-информатика", "Очная", 10, 210),
]


def get_connection(db_path: Path | str | None = None) -> sqlite3.Connection:
    """Открывает соединение с SQLite и включает проверку внешних ключей."""
    path = Path(db_path) if db_path is not None else DEFAULT_DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: Path | str | None = None, seed: bool = True) -> None:
    """Создает таблицы по схеме из design/db_schema.sql и заполняет справочник."""
    conn = get_connection(db_path)
    try:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        if seed:
            count = conn.execute("SELECT COUNT(*) FROM specialties").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """
                    INSERT INTO specialties (code, title, study_form, budget_places, min_score)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    DEFAULT_SPECIALTIES,
                )
        conn.commit()
    finally:
        conn.close()


def list_specialties(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Возвращает список направлений подготовки."""
    return conn.execute(
        "SELECT id, code, title, study_form, budget_places, min_score FROM specialties ORDER BY code"
    ).fetchall()


def add_specialty(
    conn: sqlite3.Connection,
    code: str,
    title: str,
    study_form: str,
    budget_places: int,
    min_score: int,
) -> int:
    """Добавляет новое направление подготовки."""
    if budget_places < 0:
        raise ValueError("Количество бюджетных мест не может быть отрицательным.")
    if not (0 <= min_score <= 310):
        raise ValueError("Минимальный балл должен быть в диапазоне от 0 до 310.")
    cur = conn.execute(
        """
        INSERT INTO specialties (code, title, study_form, budget_places, min_score)
        VALUES (?, ?, ?, ?, ?)
        """,
        (code.strip(), title.strip(), study_form.strip(), budget_places, min_score),
    )
    conn.commit()
    return int(cur.lastrowid)
