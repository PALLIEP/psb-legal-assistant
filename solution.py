"""Platform entry point: questions.csv -> submission.csv in the working directory."""
from __future__ import annotations
import argparse
import csv
import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from assistant_core import Assistant
from platform_config import PlatformConfig, env


def find_input(data_dir: Path, name: str, script_dir: Path | None = None, aliases: tuple[str, ...] = ()) -> Path:
    """Prefer platform data, then files shipped at the root of the submission."""
    script_dir = script_dir or Path(__file__).resolve().parent
    roots = [data_dir]
    if not data_dir.is_absolute():
        roots.append(script_dir / data_dir)
    roots.extend((Path.cwd(), script_dir))
    for root in roots:
        for filename in (name, *aliases):
            candidate = root / filename
            if candidate.is_file():
                return candidate
    raise FileNotFoundError("Не найден один из файлов: " + ", ".join((name, *aliases)))


def run(questions: Path, knowledge_base: Path, output: Path, mode: str, details: Path | None = None):
    with questions.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not {"id", "question"}.issubset(reader.fieldnames or []):
            raise ValueError("В questions.csv нужны колонки id,question")
        rows = [{"id": (row.get("id") or "").strip(), "question": (row.get("question") or "").strip()} for row in reader]
    ids = [r["id"] for r in rows]
    if not rows or any(not i.strip() for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Пустые или повторяющиеся ID")
    if any(not r["question"] or len(r["question"]) > 30_000 for r in rows):
        raise ValueError("Некорректный вопрос")
    assistant = Assistant(knowledge_base, mode)
    assistant.client.deadline = time.monotonic() + assistant.settings.run_timeout_seconds
    workers = assistant.settings.max_workers
    with ThreadPoolExecutor(max_workers=workers) as pool:
        answers = list(pool.map(lambda row: assistant.answer(row["question"]), rows))
    output.parent.mkdir(parents=True, exist_ok=True)
    temp = output.with_suffix(output.suffix + ".tmp")
    with temp.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file, quoting=csv.QUOTE_ALL, lineterminator="\n")
        writer.writerow(["id", "answer"])
        for row, answer in zip(rows, answers):
            text = answer["answer"]
            if not text.strip() or len(text) > 10_000:
                raise ValueError("Пустой или слишком длинный ответ")
            writer.writerow([row["id"], " ".join(text.split())])
    temp.replace(output)
    if details:
        details.parent.mkdir(parents=True, exist_ok=True)
        details.write_text(json.dumps([dict(id=row["id"], **answer) for row, answer in zip(rows, answers)], ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Режим: {mode}; документов: {len(assistant.kb.documents)}; фрагментов: {len(assistant.kb.chunks)}; ответов: {len(answers)}; файл: {output}")
    if mode == "offline":
        print("Локальный режим возвращает цитаты. Качество генерации LLM не проверялось.", file=sys.stderr)
    return answers


if __name__ == "__main__":
    data = PlatformConfig.from_env().data_dir
    parser = argparse.ArgumentParser()
    parser.add_argument("--questions", type=Path)
    parser.add_argument("--kb", type=Path)
    parser.add_argument("--output", type=Path, default=Path("submission.csv"))
    parser.add_argument("--details", type=Path)
    parser.add_argument("--mode", choices=("offline", "llm"), default=env("ASSISTANT_MODE", "llm"))
    args = parser.parse_args()
    run(args.questions or find_input(data, "questions.csv"),
        args.kb or find_input(data, "kb.zip", aliases=("knowledge-base.zip", "knowledge_base.zip")),
        args.output, args.mode, args.details)
