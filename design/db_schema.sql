-- Схема базы данных ИС «Абитуриент» (SQLite)

PRAGMA foreign_keys = ON;

-- Справочник направлений подготовки
CREATE TABLE IF NOT EXISTS specialties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    study_form TEXT NOT NULL DEFAULT 'Очная',
    budget_places INTEGER NOT NULL CHECK (budget_places >= 0),
    min_score INTEGER NOT NULL CHECK (min_score BETWEEN 0 AND 310)
);

-- Карточки абитуриентов (в учебном примере используются условные данные)
CREATE TABLE IF NOT EXISTS applicants (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    birth_date TEXT NOT NULL,
    doc_number TEXT NOT NULL UNIQUE,
    phone TEXT,
    email TEXT,
    ege_1 INTEGER NOT NULL CHECK (ege_1 BETWEEN 0 AND 100),
    ege_2 INTEGER NOT NULL CHECK (ege_2 BETWEEN 0 AND 100),
    ege_3 INTEGER NOT NULL CHECK (ege_3 BETWEEN 0 AND 100),
    achievements INTEGER NOT NULL DEFAULT 0 CHECK (achievements BETWEEN 0 AND 10),
    created_at TEXT NOT NULL
);

-- Заявления на поступление
CREATE TABLE IF NOT EXISTS applications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    applicant_id INTEGER NOT NULL,
    specialty_id INTEGER NOT NULL,
    priority INTEGER NOT NULL DEFAULT 1 CHECK (priority BETWEEN 1 AND 5),
    status TEXT NOT NULL DEFAULT 'Подано'
        CHECK (status IN ('Подано', 'Проверено', 'Зачислено', 'Отклонено')),
    total_score INTEGER NOT NULL CHECK (total_score BETWEEN 0 AND 310),
    submitted_at TEXT NOT NULL,
    UNIQUE (applicant_id, specialty_id),
    FOREIGN KEY (applicant_id) REFERENCES applicants (id) ON DELETE CASCADE,
    FOREIGN KEY (specialty_id) REFERENCES specialties (id) ON DELETE RESTRICT
);
