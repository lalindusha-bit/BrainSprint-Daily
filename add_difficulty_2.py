import re
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
text = path.read_text(encoding="utf-8")

# Approach: find each question dict pattern and add difficulty line
# Each question dict has structure:
#     {
#         "question": "...",
#         "options": [...],
#         "correct_index": N,
#         "category": "...",
#     }
# We'll replace '"category": "X",' with '"category": "X",\n        "difficulty": "easy",' 
# But we need to differentiate easy vs medium based on index.

# Let's parse the questions one by one using regex on the whole block
# Simpler: since there are 150 questions in a known order, first 100 easy, next 50 medium
# We can process line by line, tracking question index by counting lines that contain '"question":'

lines = text.split('\n')
out = []
question_idx = 0

for line in lines:
    if '"question":' in line:
        question_idx += 1
    # If this line is the category line of a question, add difficulty after it
    if '"category":' in line and '"difficulty"' not in line:
        # Determine difficulty
        if question_idx <= 100:
            diff = 'easy'
        elif question_idx <= 150:
            diff = 'medium'
        else:
            diff = 'hard'
        # The line should be: '        "category": "Science",'
        # We want to add difficulty line after it
        out.append(line)
        indent = '        '
        out.append(f'{indent}"difficulty": "{diff}",')
    else:
        out.append(line)

new_text = '\n'.join(out)
path.write_text(new_text, encoding='utf-8')
print(f"Processed {question_idx} questions")
