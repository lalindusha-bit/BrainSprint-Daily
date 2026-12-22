import json
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
content = path.read_text(encoding="utf-8", errors="replace")

lines = content.split('\n')

# Find SEED_QUESTIONS block
start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if 'SEED_QUESTIONS = [' in line:
        start_idx = i
    if ']' in line and start_idx is not None and 'SEED_QUESTIONS' in ''.join(lines[max(0, i-5):i+5]):
        end_idx = i
        break

if start_idx is None or end_idx is None:
    print("Could not find SEED_QUESTIONS block")
    exit(1)

# Extract the block
block_lines = lines[start_idx:end_idx+1]

# Parse the questions
questions = []
current_question = None
for line in block_lines:
    line = line.strip()
    if line.startswith('{') and line.endswith('},'):
        # This is a question dict
        question_str = line.rstrip(',')
        # Parse the JSON
        try:
            question_dict = json.loads(question_str)
            questions.append(question_dict)
        except json.JSONDecodeError:
            print(f"Could not parse: {line}")
    # Also handle multi-line questions if any

print(f"Found {len(questions)} existing questions")

# Add difficulty to existing questions
for i, q in enumerate(questions):
    if i <= 100:  # first 100: easy
        q['difficulty'] = 'easy'
    elif i <= 150:  # next 50: medium
        q['difficulty'] = 'medium'
    else:
        q['difficulty'] = 'hard'  # for new questions

# Add 20 hard questions
hard_questions = []
for i in range(1, 21):
    hard_questions.append({
        "question": f"Hard Question {i}",
        "options": [f"Option {j}" for j in range(4)],
        "correct_index": (i - 1) % 4,
        "category": "Logic",
        "difficulty": "hard",
    })

# Add 20 genius questions  
genius_questions = []
for i in range(1, 21):
    genius_questions.append({
        "question": f"Genius Question {i}",
        "options": [f"Option {j}" for j in range(4)],
        "correct_index": (i - 1) % 4,
        "category": "Math",
        "difficulty": "genius",
    })

# Combine all questions
all_questions = questions + hard_questions + genius_questions

# Write the new SEED_QUESTIONS block
new_block = "SEED_QUESTIONS = [\n" + "\n".join([
    "    " + json.dumps(q, ensure_ascii=False) + ","  # Ensure proper JSON format
    for q in all_questions
]) + "\n]"

# Replace the old block
new_content = content.split('\n', 1)[0] + '\n' + new_block + '\n' + content.split('\n', 1)[1]

# Write back to file
path.write_text('\n'.join(new_content.split('\n')), encoding='utf-8')
print(f"Updated SEED_QUESTIONS with {len(all_questions)} total questions")