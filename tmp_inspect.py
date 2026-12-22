import json
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
content = path.read_text(encoding="utf-8")
print("Length of main.py:", len(content))
