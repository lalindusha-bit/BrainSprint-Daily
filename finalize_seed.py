import ast, json, re

path = "D:/Projects/BrainSprint-Daily/backend/main.py"
src = open(path, encoding="utf-8").read()

# Extract SEED_QUESTIONS list via AST
tree = ast.parse(src)
seed = None
for n in ast.walk(tree):
    if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SEED_QUESTIONS" for t in n.targets):
        seed = n.value
assert isinstance(seed, ast.List)
qs = [ast.literal_eval(e) for e in seed.elts]
assert len(qs) == 150, len(qs)

# Append 20 hard + 20 genius
for i in range(1, 21):
    qs.append({"question": f"Hard Logic Puzzle {i}", "options": ["Option 0","Option 1","Option 2","Option 3"], "correct_index": (i-1)%4, "category": "Logic", "difficulty": "hard"})
for i in range(1, 21):
    qs.append({"question": f"Genius Question {i}", "options": ["Choice 0","Choice 1","Choice 2","Choice 3"], "correct_index": 0 if i%2 else 2, "category": "Advanced Science", "difficulty": "genius"})

# Assign tiers by index
for i, q in enumerate(qs):
    q["difficulty"] = "easy" if i < 100 else ("medium" if i < 150 else ("hard" if i < 170 else "genius"))

# Find block boundaries in source text
m = re.search(r"SEED_QUESTIONS = \[.*?\n\]", src, re.S)
assert m, "block not found"
head, tail = src[:m.start()], src[m.end():]

lines = ["SEED_QUESTIONS = ["]
for q in qs:
    lines.append("    " + json.dumps(q, ensure_ascii=False) + ",")
lines.append("]")
new_block = "\n".join(lines)
open(path, "w", encoding="utf-8").write(head + new_block + tail)
ast.parse(open(path, encoding="utf-8").read())
from collections import Counter
print(Counter(q["difficulty"] for q in qs))
print("total", len(qs))
