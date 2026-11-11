"""Package the entry point and knowledge base required by the actual uploader."""
import zipfile
from pathlib import Path

root = Path(__file__).resolve().parent
target = root / "submission.zip"
with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
    for name in ("solution.py", "assistant_core.py", "platform_config.py", "requirements.txt"):
        archive.write(root / name, name)
    archive.write(root / "data/knowledge-base.zip", "knowledge-base.zip")
print(target)
print("База knowledge-base.zip включена в корень архива по требованию загрузчика. Демо-вопросы, ответы и секреты не включены.")
