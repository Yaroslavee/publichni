"""Консольный интерфейс информационной системы «Абитуриент»."""

import sqlite3
import sys
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.applicants import (
    ALLOWED_STATUSES,
    add_applicant,
    create_application,
    delete_applicant,
    find_applicants,
    list_applicants,
    update_application_status,
)
from src.db import get_connection, init_db, list_specialties
from src.rating import export_ranking_csv, get_admission_summary, get_ranking


def ask_int(prompt: str) -> int:
    """Запрашивает целое число у пользователя."""
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Ошибка: введите целое число.")


def print_specialties(conn: sqlite3.Connection) -> None:
    rows = list_specialties(conn)
    print("\nНаправления подготовки:")
    print(f"{'ID':<3} {'Код':<10} {'Название':<38} {'Форма':<13} {'Места':<6} {'Мин.'}")
    print("-" * 80)
    for r in rows:
        print(
            f"{r['id']:<3} {r['code']:<10} {r['title']:<38} "
            f"{r['study_form']:<13} {r['budget_places']:<6} {r['min_score']}"
        )


def print_applicants(rows: list[sqlite3.Row]) -> None:
    if not rows:
        print("Записи не найдены.")
        return
    print(f"\n{'ID':<3} {'ФИО':<34} {'Документ':<12} {'ЕГЭ':<11} {'ИД':<3} {'Сумма'}")
    print("-" * 74)
    for r in rows:
        ege_str = f"{r['ege_1']}/{r['ege_2']}/{r['ege_3']}"
        print(
            f"{r['id']:<3} {r['full_name']:<34} {r['doc_number']:<12} "
            f"{ege_str:<11} {r['achievements']:<3} {r['total_score']}"
        )


def load_demo_data(conn: sqlite3.Connection) -> None:
    """Добавляет несколько условных абитуриентов для демонстрации работы системы."""
    existing = conn.execute("SELECT COUNT(*) FROM applicants").fetchone()[0]
    if existing > 0:
        print("В базе уже есть записи абитуриентов. Демо-данные не добавлялись.")
        return

    demo_people = [
        ("Смирнов Алексей Игоревич", "2008-03-14", "4501-112233", 86, 82, 79, 5, "89001112233", "smirnov@example.ru"),
        ("Кузнецова Мария Павловна", "2008-07-21", "4502-223344", 92, 88, 84, 8, "89002223344", "kuznetsova@example.ru"),
        ("Орлов Дмитрий Сергеевич", "2007-11-05", "4503-334455", 74, 71, 68, 2, "89003344556", "orlov@example.ru"),
        ("Белова Анна Андреевна", "2008-01-30", "4504-445566", 61, 58, 63, 0, "89004455667", "belova@example.ru"),
        ("Волков Артем Викторович", "2008-05-19", "4505-556677", 89, 85, 90, 6, "89005566778", "volkov@example.ru"),
    ]
    ids = []
    for person in demo_people:
        ids.append(add_applicant(conn, *person))

    # Направление 1 (09.03.03), направление 2 (09.03.01)
    create_application(conn, ids[0], 1, priority=1)
    create_application(conn, ids[1], 1, priority=1)
    create_application(conn, ids[2], 1, priority=1)
    create_application(conn, ids[3], 1, priority=2)
    create_application(conn, ids[4], 1, priority=1)
    create_application(conn, ids[1], 2, priority=2)
    create_application(conn, ids[4], 2, priority=2)
    update_application_status(conn, 2, "Проверено")
    update_application_status(conn, 5, "Проверено")
    print("Загружены 5 условных абитуриентов и 7 заявлений.")


def show_menu() -> None:
    print("\n=== ИС «Абитуриент» ===")
    print("1. Показать направления подготовки")
    print("2. Добавить абитуриента")
    print("3. Показать всех абитуриентов")
    print("4. Найти абитуриента по ФИО или документу")
    print("5. Подать заявление на направление")
    print("6. Изменить статус заявления")
    print("7. Показать конкурсный рейтинг по направлению")
    print("8. Экспортировать рейтинг в CSV")
    print("9. Сводка по приемной кампании")
    print("10. Удалить карточку абитуриента")
    print("11. Загрузить тестовые данные")
    print("0. Выход")


def main() -> None:
    init_db()
    conn = get_connection()
    try:
        while True:
            show_menu()
            choice = input("Выберите пункт: ").strip()
            try:
                if choice == "1":
                    print_specialties(conn)
                elif choice == "2":
                    fio = input("ФИО: ")
                    bdate = input("Дата рождения (ГГГГ-ММ-ДД): ")
                    doc = input("Условный номер документа: ")
                    ege1 = ask_int("Балл ЕГЭ 1 (0–100): ")
                    ege2 = ask_int("Балл ЕГЭ 2 (0–100): ")
                    ege3 = ask_int("Балл ЕГЭ 3 (0–100): ")
                    ach = ask_int("Индивидуальные достижения (0–10): ")
                    phone = input("Телефон (необязательно): ")
                    email = input("Email (необязательно): ")
                    new_id = add_applicant(conn, fio, bdate, doc, ege1, ege2, ege3, ach, phone, email)
                    print(f"Абитуриент добавлен (ID={new_id}).")
                elif choice == "3":
                    print_applicants(list_applicants(conn))
                elif choice == "4":
                    q = input("Введите фамилию или номер документа: ")
                    print_applicants(find_applicants(conn, q))
                elif choice == "5":
                    print_applicants(list_applicants(conn))
                    aid = ask_int("ID абитуриента: ")
                    print_specialties(conn)
                    sid = ask_int("ID направления: ")
                    prio = ask_int("Приоритет (1–5): ")
                    app_id = create_application(conn, aid, sid, prio)
                    print(f"Заявление зарегистрировано (ID={app_id}).")
                elif choice == "6":
                    app_id = ask_int("ID заявления: ")
                    print("Статусы:", ", ".join(ALLOWED_STATUSES))
                    st = input("Новый статус: ").strip()
                    update_application_status(conn, app_id, st)
                    print("Статус обновлен.")
                elif choice == "7":
                    print_specialties(conn)
                    sid = ask_int("ID направления: ")
                    ranking = get_ranking(conn, sid)
                    if not ranking:
                        print("По этому направлению пока нет заявлений.")
                    else:
                        print(f"\n{'№':<3} {'ID':<4} {'ФИО':<32} {'ЕГЭ':<5} {'ИД':<3} {'Итог':<6} {'Пр.':<4} {'Статус':<11} {'Прогноз'}")
                        print("-" * 88)
                        for item in ranking:
                            print(
                                f"{item['position']:<3} {item['application_id']:<4} {item['full_name']:<32} "
                                f"{item['ege_sum']:<5} {item['achievements']:<3} {item['total_score']:<6} "
                                f"{item['priority']:<4} {item['status']:<11} {item['chance']}"
                            )
                elif choice == "8":
                    print_specialties(conn)
                    sid = ask_int("ID направления: ")
                    out = export_ranking_csv(conn, sid)
                    print(f"Ведомость сохранена: {out}")
                elif choice == "9":
                    summary = get_admission_summary(conn)
                    print(f"\n{'Код':<10} {'Направление':<38} {'Мест':<6} {'Заявл.':<7} {'Конк.':<7} {'Ср.балл'}")
                    print("-" * 82)
                    for row in summary:
                        print(
                            f"{row['code']:<10} {row['title']:<38} {row['budget_places']:<6} "
                            f"{row['applications']:<7} {row['competition']:<7} {row['avg_score']}"
                        )
                elif choice == "10":
                    aid = ask_int("ID абитуриента для удаления: ")
                    delete_applicant(conn, aid)
                    print("Карточка удалена.")
                elif choice == "11":
                    load_demo_data(conn)
                elif choice == "0":
                    print("Работа завершена.")
                    break
                else:
                    print("Неизвестный пункт меню.")
            except (ValueError, sqlite3.IntegrityError) as exc:
                print(f"Ошибка: {exc}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
