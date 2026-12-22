import re

with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    content = f.read()

# Find SEED_QUESTIONS block
lines = content.split('\n')
start_idx = None
for i, line in enumerate(lines):
    if line.strip().startswith('SEED_QUESTIONS = ['):
        start_idx = i
        break
        
if start_idx is None:
    raise Exception("SEED_QUESTIONS not found")

# Find end of block (next line that is just ']')
end_idx = None
for i in range(start_idx + 1, len(lines)):
    if lines[i].strip() == ']':
        end_idx = i
        break
        
if end_idx is None:
    raise Exception("Could not find end of SEED_QUESTIONS")

# Extract the block
block_lines = lines[start_idx:end_idx+1]

# We'll process the block - add difficulty to each item
new_block_lines = []

# We need to find each dict item. Items start with '{' and end with '}', 
# and items are separated by commas (but last item has no trailing comma)
items = []
current = ""
for line in block_lines:
    stripped = line.strip()
    if stripped.startswith('{') and stripped.endswith('},'):
        # This is a complete item except for the trailing comma
        current += stripped.rstrip(',') + '\n'
        items.append(current)
        current = ""
    elif stripped.startswith('{') and '}' in stripped:
        # Last item without trailing comma
        current += stripped + '\n'
        items.append(current)
        current = ""
    elif '{' in stripped:
        current += stripped + '\n'
    elif current:
        current += stripped + '\n'

print(f"Found {len(items)} items in SEED_QUESTIONS")

# Process each item to add difficulty
for i, item_text in enumerate(items):
    # Parse the dict - we'll use a simple approach since it's Python syntax
    # Find "category" line and insert difficulty before it
    lines_dict = item_text.strip().split('\n')
    new_lines = []
    added_difficulty = False
    
    for line in lines_dict:
        line = line.strip()
        if line.startswith('"category":'):
            # Insert difficulty before category
            if not added_difficulty:
                new_lines.append('        "difficulty": "easy" if ' + str(i) + '< 100 else "medium",')
                added_difficulty = True
            new_lines.append(line)
        elif line.startswith('"category":') and i >= 100:  # Medium difficulty items
            if not added_difficulty:
                new_lines.append('        "difficulty": "medium",')
                added_difficulty = True
            new_lines.append(line)
        else:
            new_lines.append(line)
            
    new_block_lines.append("\n".join(new_lines))

# Add new hard and genius questions (20 each)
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

# Combine all items
all_items = items + hard_questions + genius_questions

# Build new block
new_block = "SEED_QUESTIONS = ["
for i, item in enumerate(all_items):
    if i > 0:
        new_block += ",\n"
    # Convert item to proper dict format
    item_str = "    {\n"
    for key, value in item.items():
        if isinstance(value, str):
            item_str += f"        \"{key}\": \"{value}\",\n"
        elif isinstance(value, int):
            item_str += f"        \"{key}\": {value},\n"
        elif isinstance(value, list):
            opts = ", ".join(f'"{v}"' for v in value)
            item_str += f"        \"options\": [{opts}],\n"
        elif isinstance(value, bool) or value is None:
            item_str += f"        \"{key}\": {str(value)},\n"
    item_str += "    }\n"
    new_block += item_str

new_block += "\n]"

# Replace the old block
new_content = content.replace(block_lines[0], new_block)

# Write back
with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "w", encoding="utf-8") as f:
    f.write(new_content)

print("Difficulty tags added successfully.")