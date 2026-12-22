with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    content = f.read()

# Count Hard Logic Puzzle blocks (each starts with { "question": "Hard Logic Puzzle")
hard = content.count('"question": "Hard Logic Puzzle')
# Count Genius Question blocks
genius = content.count('"question": "Genius Question')
print(f"Hard Logic Puzzle entries: {hard}")
print(f"Genius Question entries: {genius}")

# Total seed questions in SEED_QUESTIONS list (count from lines 100-418)
seed_block = content[99:419]  # approx
import re
seed_qs = re.findall(r'"question": "(.*?)",', seed_block)
print(f"Total questions in SEED_QUESTIONS list: {len(seed_qs)}")

# Total options_json entries?
options = content.count('"options_json"')
print(f"options_json entries: {options}")
