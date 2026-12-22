import json
import re

PATH = r"D:\Projects\BrainSprint-Daily\backend\main.py"
with open(PATH, "r", encoding="utf-8", errors="ignore") as f:
    content = f.read()

# Find SEED_QUESTIONS block
start_marker = "SEED_QUESTIONS = ["
start_idx = content.find(start_marker)
if start_idx == -1:
    raise Exception("SEED_QUESTIONS = [ not found")

# Find the closing bracket that matches this list
lines = content.split('\n')
start_line = None
for i, line in enumerate(lines):
    if line.strip().startswith('SEED_QUESTIONS = ['):
        start_line = i
        break

end_line = None
for i in range(start_line + 1, len(lines)):
    stripped = lines[i].strip()
    if stripped == ']':
        end_line = i
        break

if start_line is None or end_line is None:
    raise Exception("Could not find SEED_QUESTIONS block boundaries")

print(f"SEED_QUESTIONS block: lines {start_line+1} to {end_line+1}")

# Read block lines
block_lines = lines[start_line:end_line+1]

# Parse items from Python dict syntax (trailing commas are valid Python, not JSON)
# Find each dict by tracking braces
items_text = []
current_item = ""
depth = 0
in_item = False

for line in block_lines:
    stripped = line.strip()
    if stripped == 'SEED_QUESTIONS = [':
        continue
    if stripped == ']':
        continue
    for ch in line:
        if ch == '{':
            if depth == 0:
                in_item = True
                current_item = line + "\n"
            depth += 1
        elif ch == '}':
            depth -= 1
            current_item += line + "\n"
            if depth == 0:
                items_text.append(current_item)
                current_item = ""
                in_item = False
        elif in_item:
            current_item += line + "\n"

print(f"Found {len(items_text)} question dicts")

# Add difficulty to each item based on index (first 100 → easy, remaining → medium)
processed_items = []
for i, item_text in enumerate(items_text):
    difficulty = "easy" if i < 100 else "medium"
    # Insert "difficulty": "easy" or "medium" before "category": line
    lines_item = item_text.rstrip('\n').split('\n')
    new_lines = []
    inserted = False
    for l in lines_item:
        stripped_l = l.strip()
        if stripped_l.startswith('"category":') and not inserted:
            indent = l[:len(l) - len(l.lstrip())]
            new_lines.append(f'{indent}"difficulty": "{difficulty}",')
            inserted = True
        new_lines.append(l)
    if not inserted:
        new_lines.append(f'    "difficulty": "{difficulty}",')
    processed_items.append('\n'.join(new_lines))

print(f"Processed {len(processed_items)} items with difficulty tags")

# Add 20 hard questions
hard_questions = []
for i in range(20):
    hard_questions.append({
        "question": f"Hard Logic Puzzle {i+1}",
        "options": [f"Option {j}" for j in range(4)],
        "correct_index": i % 4,
        "category": "Logic",
        "difficulty": "hard",
    })

# Add 20 genius questions
genius_questions = []
for i in range(20):
    genius_questions.append({
        "question": f"Genius Question {i+1}",
        "options": [f"Choice {j}" for j in range(4)],
        "correct_index": (i * 2) % 4,
        "category": "Advanced Science",
        "difficulty": "genius",
    })

# Serialize each item for Python dict output
def serialize_item(item):
    lines = []
    lines.append('    {')
    lines.append(f'        "question": {json.dumps(item["question"])},')
    opts = ", ".join(json.dumps(o) for o in item["options"])
    lines.append(f'        "options": [{opts}],')
    lines.append(f'        "correct_index": {item["correct_index"]},')
    lines.append(f'        "category": {json.dumps(item["category"])},')
    lines.append(f'        "difficulty": {json.dumps(item["difficulty"])}')
    lines.append('    }')
    return '\n'.join(lines)

# Build the new block
new_block_lines = []
new_block_lines.append("SEED_QUESTIONS = [")

for i, item in enumerate(processed_items):
    if i > 0:
        new_block_lines.append(',')
    new_block_lines.append(item.strip())

for item in hard_questions + genius_questions:
    new_block_lines.append(',')
    new_block_lines.append(serialize_item(item))

new_block_lines.append('')
new_block_lines.append(']')

new_block = '\n'.join(new_block_lines)

# Replace old block with new block in lines
new_lines = lines[:start_line] + [new_block] + lines[end_line+1:]

with open(PATH, "w", encoding="utf-8") as f:
    f.write('\n'.join(new_lines))

print(f"Done!")
print(f"Total items after update: {len(processed_items) + 40}")

# Quick verification
f2 = open(PATH, encoding="utf-8", errors="ignore")
c2 = f2.read()
easy_count = len(re.findall(r'\"difficulty\": \"easy\"', c2))
medium_count = len(re.findall(r'\"difficulty\": \"medium\"', c2))
hard_count = len(re.findall(r'\"difficulty\": \"hard\"', c2))
genius_count = len(re.findall(r'\"difficulty\": \"genius\"', c2))
print(f"Easy: {easy_count}, Medium: {medium_count}, Hard: {hard_count}, Genius: {genius_count}")
f2.close()
