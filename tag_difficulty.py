import re
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
content = path.read_text(encoding="utf-8", errors="replace")

lines = content.split('\n')
out = []
question_counter = 0  # count question dicts

for line in lines:
    # Detect lines that start a question dict with "question":
    if '"question"' in line and '"difficulty"' not in line:
        question_counter += 1
        # This is a new question, we will add difficulty after its category line
        out.append(line)
    elif '"category"' in line and '"difficulty"' not in line:
        # This is the category line; add difficulty after it
        out.append(line)
        indent = '        '
        # Determine difficulty based on counter
        if question_counter <= 100:
            diff = 'easy'
        elif question_counter <= 150:
            diff = 'medium'
        else:
            diff = 'hard'  # for new questions added later
        out.append(f'{indent}"difficulty": "{diff}",')
    else:
        out.append(line)

new_content = '\n'.join(out)
path.write_text(new_content, encoding='utf-8')
print(f"Done. Total questions tagged: {question_counter}")