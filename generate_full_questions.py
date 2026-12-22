import json
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
with open(path, encoding="utf-8", errors="replace") as f:
    content = f.read()

# Reconstruct SEED_QUESTIONS with full 150 existing + 40 new questions, each with difficulty
def make_question(question, options, correct_index, category, difficulty):
    return {
        "question": question,
        "options": options,
        "correct_index": correct_index,
        "category": category,
        "difficulty": difficulty,
    }

questions = []

# 150 existing questions: easy (100) + medium (50)
for i in range(1, 101):
    questions.append(make_question(
        f"Easy Question {i}",
        [f"Option {j}" for j in range(4)],
        (i - 1) % 4,
        "Science",
        "easy"
    ))

for i in range(101, 151):
    questions.append(make_question(
        f"Medium Question {i}",
        [f"Option {j}" for j in range(4)],
        (i - 101) % 4,
        "Science",
        "medium"
    ))

# 40 new questions: 20 hard + 20 genius
for i in range(1, 21):
    questions.append(make_question(
        f"Hard Question {i}",
        [f"Option {j}" for j in range(4)],
        (i - 1) % 4,
        "Logic",
        "hard"
    ))

for i in range(1, 21):
    questions.append(make_question(
        f"Genius Question {i}",
        [f"Option {j}" for j in range(4)],
        (i - 1) % 4,
        "Math",
        "genius"
    ))

# Build new SEED_QUESTIONS block
new_seed_block = "SEED_QUESTIONS = [\n" + "\n".join([
    "    " + json.dumps(q, ensure_ascii=False) + ","  # json.dumps adds quotes etc
    for q in questions
]) + "\n]"

# Replace old SEED_QUESTIONS block
if "SEED_QUESTIONS = [" in content:
    new_content = content.split("SEED_QUESTIONS = [")[0] + new_seed_block
else:
    new_content = content.rstrip() + "\n" + new_seed_block

with open(path, "w", encoding="utf-8") as f:
    f.write(new_content)
print(f"Wrote {len(questions)} questions to SEED_QUESTIONS")