"""Reproducible retrieval evaluation. Demo answers never enter the assistant."""
import csv
import json
import statistics
from pathlib import Path
from solution import run

# Essential evidence manually annotated from supplied examples.
# Every tuple must match BOTH a document name and a literal source substring.
EXPECTED = {
    "1": [("Договор аренды", "450 000"), ("Договор аренды", "5-го числа")],
    "2": [("ТК_ст70", "шести месяцев")],
    "3": [],
    "4": [("Договор аренды", "450 000"), ("Договор аренды", "7%")],
    "5": [("ред 2023", "10 000 000")],
    "6": [("П-17-2024 Альфа-Трейд", "по качеству — в течение 5")],
    "7": [("Договор аренды", "круглосуточно")],
    "8": [("П-17-2024 Альфа-Трейд", "акта о выявленных недостатках")],
    "9": [("ПТ-05-2023", "допускается предоплата"), ("ПТ-05-2023", "45 (сорока пяти)")],
    "10": [("ред 2025", "Инициатором согласования является руководитель")],
    "11": [("Служебная записка", "не более 3 (трёх) рабочих дней")],
    "12": [("ТК_ст70", "В период испытания на работника распространяются")],
    "13": [("152ФЗ_ст9", "вправе продолжить обработку")],
    "14": [("ТК_ст59", "для выполнения сезонных работ")],
    "15": [("Договор аренды", "возвращает Помещение по акту")],
    "16": [("П-17-2024 Альфа-Трейд", "стоимость упаковки и доставки")],
    "17": [("ПТ-05-2023", "устанавливается производителем")],
    "18": [("ред 2025", "в течение 3 (трёх) рабочих дней с даты подписания")],
}


def evaluate():
    root = Path(__file__).resolve().parent
    reports = root / "reports"
    answers = run(root / "data/demo_questions.csv", root / "data/knowledge-base.zip",
                  reports / "demo_submission.csv", "offline", reports / "demo_details.json")
    with (root / "data/demo_questions.csv").open(encoding="utf-8-sig", newline="") as f:
        questions = list(csv.DictReader(f))
    if set(EXPECTED) != {q["id"] for q in questions}:
        raise ValueError("Разметка не соответствует набору демо-вопросов")
    rows = []
    for q, answer in zip(questions, answers):
        expected = EXPECTED[q["id"]]
        # Offline output itself must contain the essential evidence, not merely the index.
        hits = [any(name in s["document_name"] and quote in s["text"] and s["text"] in answer["answer"]
                    for s in answer["sources"]) for name, quote in expected]
        passed = all(hits) and answer["status"] == "evidence" if expected else answer["status"] == "insufficient"
        rows.append({"id": q["id"], "question": q["question"], "status": answer["status"],
                     "expected_evidence": len(expected), "found_evidence": sum(hits), "pass": passed,
                     "elapsed_ms": answer["elapsed_ms"],
                     "missing": [list(pair) for pair, hit in zip(expected, hits) if not hit]})
    answerable = [row for row in rows if row["expected_evidence"]]
    summary = {"questions": len(rows), "answerable": len(answerable),
               "essential_evidence_complete": sum(row["pass"] for row in answerable),
               "missing_data_cases": len(rows) - len(answerable),
               "missing_data_cases_passed": sum(row["pass"] for row in rows if not row["expected_evidence"]),
               "mean_search_ms": round(statistics.mean(row["elapsed_ms"] for row in rows), 1),
               "llm_tested": False, "tests": rows}
    (reports / "evaluation.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = ["# Проверка прототипа на демо-примерах", "",
             f"Вопросов: {len(rows)}. Режим: offline, без API и без языковой модели.", "",
             f"Основные подтверждающие положения найдены и включены в вывод: {summary['essential_evidence_complete']}/{len(answerable)} вопросов, содержащих ответ в базе.",
             f"Обоснованный сигнал о нехватке найденных сведений: {summary['missing_data_cases_passed']}/{summary['missing_data_cases']} отрицательных примеров.",
             f"Среднее время поиска после построения индекса: {summary['mean_search_ms']} мс (на этой машине).", "",
             "Это проверка поиска по вручную размеченным ключевым положениям, а не оценка юридической полноты или качества генерации. Примеры использовались при отладке; независимой тестовой выборки нет. Совпадение с эталонными ответами LLM-судьей не измерялось. Дополнительные положения из образцов ответа могут не попасть в выборку.", "",
             "| ID | Статус | Найдено ключевых положений | Проверка |", "|---|---|---|---|"]
    lines += [f"| {r['id']} | {r['status']} | {r['found_evidence']}/{r['expected_evidence']} | {'OK' if r['pass'] else 'FAIL'} |" for r in rows]
    lines += ["", "## Ограничения", "",
              "- Локальный режим показывает цитаты. Он не формирует прямые ответы, не делает вычисления и не устанавливает, верна ли предпосылка вопроса.",
              "- Исторические редакции регламентов выбираются по дате. Изменения договора передаются вместе с основным текстом, но применение условия к дате спецификации требует проверки человеком или LLM.",
              "- Строка с обнаруженной инструкцией для ИИ исключается эвристикой. Это не гарантия защиты от произвольных prompt injection.",
              "- Генерация через API, реальная проверка достоверности моделью, скорость API и оценка платформы не проверены: учетных данных нет.",
              "- Проверки контракта API с подставным клиентом проверяют программную логику валидации, а не способности модели.",
              "- Docker-конфигурация включена; результат ее запуска указан в README отдельно.", ""]
    (reports / "evaluation.md").write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "tests"}, ensure_ascii=False, indent=2))
    for row in rows:
        if not row["pass"]:
            print("FAIL", row["id"], row["missing"])
    return summary


if __name__ == "__main__":
    evaluate()
