"""Расчет конкурсного рейтинга, сводная статистика и экспорт в CSV."""

import csv
from pathlib import Path
import sqlite3

from .db import DATA_DIR


def get_ranking(conn: sqlite3.Connection, specialty_id: int) -> list[dict]:
    """Возвращает отсортированный конкурсный список по выбранному направлению."""
    spec = conn.execute(
        "SELECT id, code, title, budget_places, min_score FROM specialties WHERE id = ?",
        (specialty_id,),
    ).fetchone()
    if spec is None:
        raise ValueError(f"Направление с ID={specialty_id} не найдено.")

    rows = conn.execute(
        """
        SELECT app.id AS application_id,
               a.id AS applicant_id,
               a.full_name,
               a.doc_number,
               a.ege_1, a.ege_2, a.ege_3, a.achievements,
               app.total_score,
               app.priority,
               app.status,
               app.submitted_at
        FROM applications app
        JOIN applicants a ON a.id = app.applicant_id
        WHERE app.specialty_id = ? AND app.status != 'Отклонено'
        ORDER BY app.total_score DESC, app.priority ASC, app.submitted_at ASC
        """,
        (specialty_id,),
    ).fetchall()

    budget_places = int(spec["budget_places"])
    min_score = int(spec["min_score"])
    ranking: list[dict] = []
    for pos, row in enumerate(rows, start=1):
        passed_min = row["total_score"] >= min_score
        chance = "Бюджет" if (passed_min and pos <= budget_places) else ("Резерв" if passed_min else "Ниже порога")
        ranking.append(
            {
                "position": pos,
                "application_id": row["application_id"],
                "full_name": row["full_name"],
                "doc_number": row["doc_number"],
                "ege_sum": row["ege_1"] + row["ege_2"] + row["ege_3"],
                "achievements": row["achievements"],
                "total_score": row["total_score"],
                "priority": row["priority"],
                "status": row["status"],
                "chance": chance,
            }
        )
    return ranking


def get_admission_summary(conn: sqlite3.Connection) -> list[dict]:
    """Считает сводную статистику конкурса по всем направлениям."""
    rows = conn.execute(
        """
        SELECT s.id, s.code, s.title, s.budget_places, s.min_score,
               COUNT(CASE WHEN app.status != 'Отклонено' THEN 1 END) AS total_apps,
               COUNT(CASE WHEN app.status = 'Зачислено' THEN 1 END) AS enrolled,
               ROUND(AVG(CASE WHEN app.status != 'Отклонено' THEN app.total_score END), 1) AS avg_score
        FROM specialties s
        LEFT JOIN applications app ON app.specialty_id = s.id
        GROUP BY s.id
        ORDER BY s.code
        """
    ).fetchall()

    summary: list[dict] = []
    for row in rows:
        places = int(row["budget_places"])
        apps = int(row["total_apps"])
        competition = round(apps / places, 2) if places > 0 else 0.0
        summary.append(
            {
                "code": row["code"],
                "title": row["title"],
                "budget_places": places,
                "applications": apps,
                "enrolled": int(row["enrolled"]),
                "competition": competition,
                "avg_score": row["avg_score"] if row["avg_score"] is not None else 0.0,
            }
        )
    return summary


def export_ranking_csv(
    conn: sqlite3.Connection,
    specialty_id: int,
    output_path: Path | str | None = None,
) -> Path:
    """Выгружает конкурсный список по направлению в CSV (UTF-8 with BOM)."""
    spec = conn.execute(
        "SELECT code, title FROM specialties WHERE id = ?",
        (specialty_id,),
    ).fetchone()
    if spec is None:
        raise ValueError(f"Направление с ID={specialty_id} не найдено.")

    ranking = get_ranking(conn, specialty_id)
    if output_path is None:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        safe_code = spec["code"].replace(".", "_")
        target = DATA_DIR / f"rating_{safe_code}.csv"
    else:
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)

    with target.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f, delimiter=";")
        writer.writerow(
            [
                "Место",
                "№ заявления",
                "ФИО",
                "Документ",
                "Сумма ЕГЭ",
                "ИД",
                "Итоговый балл",
                "Приоритет",
                "Статус",
                "Прогноз",
            ]
        )
        for item in ranking:
            writer.writerow(
                [
                    item["position"],
                    item["application_id"],
                    item["full_name"],
                    item["doc_number"],
                    item["ege_sum"],
                    item["achievements"],
                    item["total_score"],
                    item["priority"],
                    item["status"],
                    item["chance"],
                ]
            )
    return target
