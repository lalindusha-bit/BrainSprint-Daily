import json

hard_questions = []
for i in range(20):
    hard_questions.append({
        "question": f"Hard Logic Puzzle {i+1}",
        "options": [f"Option {j}" for j in range(4)],
        "correct_index": i % 4,
        "category": "Logic",
        "difficulty": "hard",
    })

genius_questions = []
for i in range(20):
    genius_questions.append({
        "question": f"Genius Question {i+1}",
        "options": [f"Choice {j}" for j in range(4)],
        "correct_index": (i * 2) % 4,
        "category": "Advanced Science",
        "difficulty": "genius",
    })

with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8", errors="ignore") as f:
    content = f.read()

start_idx = content.find("SEED_QUESTIONS = [")
if start_idx == -1:
    raise Exception("SEED_QUESTIONS = [ not found")

# Find the end of the list: locate the closing ']' that matches this opening
end_idx = content.find('\n]', start_idx)
if end_idx == -1:
    raise Exception("Closing ']' not found")

# The list content is between "SEED_QUESTIONS = [\n" and "\n]"
# After this position is '\n]' (two chars: newline and ])
# We'll insert new items between the last existing item and closing ']'
# Existing list ends with ...    },
# followed by \n]
# We want to change it to: ...    },
#    { new item ... },
#    { new item ... },
#    ...
# ]
# So we replace '\n]' with ',<new_items>\n]'

# Build new items text - each new item ends with comma except we handle it properly
new_items_text = ""
for item in hard_questions + genius_questions:
    new_items_text += '    {\n'
    new_items_text += f'        "question": {json.dumps(item["question"])},\n'
    options = ", ".join(f'"{o}"' for o in item["options"])
    new_items_text += f'        "options": [{options}],\n'
    new_items_text += f'        "correct_index": {item["correct_index"]},\n'
    new_items_text += f'        "category": {json.dumps(item["category"])},\n'
    new_items_text += f'        "difficulty": {json.dumps(item["difficulty"])}\n'
    new_items_text += '    },\n'

# Remove trailing comma from last new item
new_items_text = new_items_text.rstrip(',\n') + '\n'

# Combine: everything up to '\n]' + new_items + '\n]' + rest
# (existing last item already ends with '},' comma)
new_content = content[:end_idx] + '\n' + new_items_text + content[end_idx:]

with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "w", encoding="utf-8") as f:
    f.write(new_content)

print("Added 40 new questions")
