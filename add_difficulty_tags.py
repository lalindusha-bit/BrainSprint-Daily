import re
from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
text = path.read_text(encoding="utf-8")

# Pattern: a question dict ends with "category": "X", then "    }," 
# We'll process question by question using a counter
# Approach: iterate through lines, track question index
lines = text.split('\n')
out = []
question_count = 0

i = 0
while i < len(lines):
    line = lines[i]
    # Detect start of a question dict (line with "question":)
    if '"question":' in line and '"""' not in line:
        # This is a question dict line; we need to find its category line later
        question_count += 1
        out.append(line)
        # Copy following lines until we hit the category line
        # Then after category line, add difficulty
        # Find the category line for this question
        j = i + 1
        while j < len(lines) and '"category":' not in lines[j]:
            out.append(lines[j])
            j += 1
        if j < len(lines) and '"category":' in lines[j]:
            # Copy the category line
            out.append(lines[j])
            # Determine difficulty based on question_count
            if question_count <= 100:
                diff = 'easy'
            elif question_count <= 150:
                diff = 'medium'
            else:
                diff = 'hard'
            indent = '        '
            out.append(f'{indent}"difficulty": "{diff}",')
            i = j + 1
            continue
        else:
            i = j
            continue
    else:
        out.append(line)
        i += 1

new_text = '\n'.join(out)
path.write_text(new_text, encoding='utf-8')
print(f"Added difficulty tags to {question_count} questions")
