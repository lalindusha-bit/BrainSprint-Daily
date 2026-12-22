import re

PATH = r"D:\Projects\BrainSprint-Daily\backend\main.py"
with open(PATH, "r", encoding="utf-8", errors="ignore") as f:
    c = f.read()

easy_count = len(re.findall(r'"difficulty": "easy"', c))
medium_count = len(re.findall(r'"difficulty": "medium"', c))
print(f"Easy tags: {easy_count}")
print(f"Medium tags: {medium_count}")
