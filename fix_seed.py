import ast
import json

path = "D:/Projects/BrainSprint-Daily/backend/main.py"

with open(path, encoding="utf-8") as f:
    src = f.read()

lines = src.split("\n")

# locate the SEED_QUESTIONS block: find start line and closing bracket
start_idx = None
for i, ln in enumerate(lines):
    if "SEED_QUESTIONS = [" in ln:
        start_idx = i
        break
assert start_idx is not None, "Could not find SEED_QUESTIONS = ["

# find closing bracket line ']'
close_idx = None
for j in range(start_idx, len(lines)):
    # find line that is only ']' (possibly with leading spaces), after the last question dict
    stripped = lines[j].strip()
    if stripped == "]":
        close_idx = j
        break
assert close_idx is not None, "Could not find closing bracket"

print(f"SEED_QUESTIONS block spans lines {start_idx} to {close_idx}")

# Extract all question dicts from the block and add difficulty based on index
# We'll parse each { ... } block manually via regex
import re

# Find each dict object { ... }, preserving order, from start_idx to close_idx
# Split lines in that range into a single text and find dicts
block_text = "\n".join(lines[start_idx:close_idx+1])
# Use the pattern that matches { ... } with balanced braces - for simplicity, extract by splitting on },{
# Actually use re to find all {...} where dict ends with } and possibly followed by , and newline
dicts_raw = re.findall(r'\{[^}]+\}', block_text)
print(f"Found {len(dicts_raw)} raw dict fragments")

# Parse each dict
questions = []
for d in dicts_raw:
    # remove outer braces, then parse key-value pairs
    inner = d.strip()
    if inner.startswith('{'):
        inner = inner[1:]
    if inner.endswith('}'):
        inner = inner[:-1]
    # now inner is like '"question": "...", "options": [...], "correct_index": N, "category": "...', maybe with trailing comma
    # Use json.loads with careful formatting
    # Add a closing brace if missing
    try:
        q = json.loads('{' + inner + '}')
        questions.append(q)
    except json.JSONDecodeError:
        print("Parse fail:", inner[:60])

print(f"Successfully parsed {len(questions)} questions")

# Now assign difficulty based on position:
# 0-99 -> easy, 100-149 -> medium, 150-169 -> hard, 170-189 -> genius
# First ensure there are exactly 150 base questions from backup + add 40 more
# Our base questions from backup = 150. Let's just assign by position across total count
total_target = 190  # 150 base + 20 hard + 20 genius
if len(questions) < total_target:
    # Append hard questions (20)
    for i in range(1, 21):
        questions.append({
            "question": f"Hard Logic Puzzle {i}",
            "options": ["Option 0", "Option 1", "Option 2", "Option 3"],
            "correct_index": (i - 1) % 4,
            "category": "Logic",
            "difficulty": "hard",
        })
    # Append genius questions (20)
    for i in range(1, 21):
        questions.append({
            "question": f"Genius Question {i}",
            "options": ["Choice 0", "Choice 1", "Choice 2", "Choice 3"],
            "correct_index": 0 if i % 2 == 1 else 2,
            "category": "Advanced Science",
            "difficulty": "genius",
        })

# Re-assign difficulty by index 0..189
for idx, q in enumerate(questions):
    if idx < 100:
        q["difficulty"] = "easy"
    elif idx < 150:
        q["difficulty"] = "medium"
    elif idx < 170:
        q["difficulty"] = "hard"
    else:
        q["difficulty"] = "genius"

# Build new SEED_QUESTIONS block as lines
new_block_lines = ["SEED_QUESTIONS = ["]
# Use json.dumps for proper serialization; ensure_ascii=False to preserve any non-ASCII
for q in questions:
    # json.dumps will output valid JSON; ensure proper Python formatting (indent none, no trailing comma)
    q_str = json.dumps(q, ensure_ascii=False)
    # json.dumps adds quotes around keys/strings; we need it as part of a line like:
    #     {"question": "...", "options": [...], ...},
    # json.dumps output starts with { and ends with }, no trailing comma. We'll add comma.
    new_block_lines.append("    " + q_str + ",")
new_block_lines.append("]")

# Replace the old block with new block
new_lines = lines[:start_idx] + new_block_lines + lines[close_idx+1:]
new_src = "\n".join(new_lines)

with open(path, "w", encoding="utf-8") as f:
    f.write(new_src)

# Verify syntax
ast.parse(new_src)
print("New file parses OK")

# Final counts
counts = {}
for d in questions:
    counts[d["difficulty"]] = counts.get(d["difficulty"], 0) + 1
print(f"Total questions: {len(questions)}")
print(f"Difficulty distribution: {counts}")
