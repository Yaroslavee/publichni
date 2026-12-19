"""Проверки основной логики ИС «Абитуриент»."""

import tempfile
import unittest
from pathlib import Path

from src.applicants import (
    add_applicant,
    create_application,
    delete_applicant,
    find_applicants,
    update_application_status,
)
from src.db import add_specialty, get_connection, init_db
from src.rating import export_ranking_csv, get_admission_summary, get_ranking


class TestAbiturientIS(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp.name) / "test.db"
        init_db(self.db_path, seed=False)
        self.conn = get_connection(self.db_path)
        self.spec_id = add_specialty(self.conn, "09.03.03", "Прикладная информатика", "Очная", 2, 180)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp.cleanup()

    def test_add_and_find_applicant(self) -> None:
        aid = add_applicant(self.conn, "Иванов Петр Сергеевич", "2008-04-12", "4500-001122", 80, 75, 70, 5)
        found = find_applicants(self.conn, "Иванов")
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["id"], aid)
        self.assertEqual(found[0]["total_score"], 230)

    def test_invalid_score_raises(self) -> None:
        with self.assertRaises(ValueError):
            add_applicant(self.conn, "Петров Иван", "2008-01-10", "4500-002233", 105, 70, 70, 0)
        with self.assertRaises(ValueError):
            add_applicant(self.conn, "Петров Иван", "2008-01-10", "4500-002234", 80, 70, 70, 12)

    def test_ranking_and_export_csv(self) -> None:
        a1 = add_applicant(self.conn, "Сидорова Анна", "2008-02-02", "4501-100001", 90, 90, 85, 5)  # 270
        a2 = add_applicant(self.conn, "Новиков Егор", "2008-03-03", "4501-100002", 80, 75, 70, 0)   # 225
        a3 = add_applicant(self.conn, "Громов Олег", "2008-06-06", "4501-100003", 50, 55, 60, 0)    # 165

        create_application(self.conn, a2, self.spec_id, priority=1)
        create_application(self.conn, a1, self.spec_id, priority=1)
        create_application(self.conn, a3, self.spec_id, priority=2)

        ranking = get_ranking(self.conn, self.spec_id)
        self.assertEqual([r["full_name"] for r in ranking], ["Сидорова Анна", "Новиков Егор", "Громов Олег"])
        self.assertEqual([r["chance"] for r in ranking], ["Бюджет", "Бюджет", "Ниже порога"])

        csv_path = Path(self.tmp.name) / "out.csv"
        export_ranking_csv(self.conn, self.spec_id, csv_path)
        self.assertTrue(csv_path.exists())
        text = csv_path.read_text(encoding="utf-8-sig")
        self.assertIn("Сидорова Анна", text)
        self.assertIn("270", text)

    def test_status_and_summary(self) -> None:
        a1 = add_applicant(self.conn, "Соколова Дарья", "2008-09-10", "4501-200001", 85, 80, 75, 4)
        app_id = create_application(self.conn, a1, self.spec_id, priority=1)
        update_application_status(self.conn, app_id, "Зачислено")
        summary = get_admission_summary(self.conn)
        self.assertEqual(summary[0]["applications"], 1)
        self.assertEqual(summary[0]["enrolled"], 1)
        delete_applicant(self.conn, a1)
        self.assertEqual(get_ranking(self.conn, self.spec_id), [])


if __name__ == "__main__":
    unittest.main()
