import re
with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r') as f:
    text = f.read()
easy = len(re.findall(r'"difficulty": "easy"', text))
medium = len(re.findall(r'"difficulty": "medium"', text))
hard = len(re.findall(r'"difficulty": "hard"', text))
genius = len(re.findall(r'"difficulty": "genius"', text))
print(f"easy: {easy}")
print(f"medium: {medium}")
print(f"hard: {hard}")
print(f"genius: {genius}")