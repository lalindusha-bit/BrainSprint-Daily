import json
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
content = path.read_text(encoding="utf-8", errors="replace")

# Let's inspect where get_daily_questions and QuizQuestion are
print("File length:", len(content))
