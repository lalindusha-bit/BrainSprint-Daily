import json
import re

PATH = r"D:\Projects\BrainSprint-Daily\backend\main.py"
with open(PATH, "r", encoding="utf-8") as f:
    lines = f.readlines()

# Find SEED_QUESTIONS block
seed_start = None
for i, line in enumerate(lines):
    if line.strip().startswith("SEED_QUESTIONS = ["):
        seed_start = i
        break
assert seed_start is not None, "SEED_QUESTIONS not found"

# Find end: next top-level line that is just ']'
seed_end = None
for i in range(seed_start + 1, len(lines)):
    if lines[i].strip() == "]":
        seed_end = i
        break
assert seed_end is not None, "End of SEED_QUESTIONS not found"

# Build the raw block text and parse item dicts
block_text = "\n".join(lines[seed_start:seed_end+1])

# Remove 'SEED_QUESTIONS = ' prefix
data_text = block_text.split("= [", 1)[1].rsplit("]", 1)[0]

# Find each item dict using brace counting
items = []
buf = ""
depth = 0
in_item = False
for ch in data_text:
    if ch == "{":
        if depth == 0:
            in_item = True
            buf = "{"
            depth = 1
        else:
            buf += ch
            depth += 1
    elif ch == "}":
        depth -= 1
        buf += ch
        if depth == 0:
            try:
                items.append(json.loads(buf))
            except json.JSONDecodeError as e:
                print("JSON parse error:", e, "in:", buf[:80])
            buf = ""
            in_item = False
    elif in_item:
        buf += ch

print(f"Parsed {len(items)} items from SEED_QUESTIONS")

# Add difficulty to existing items (first ~100 easy, rest medium)
for i, item in enumerate(items):
    item["difficulty"] = "easy" if i < 100 else "medium"

# Add 20 hard questions
hard_qs = [
    ("If 3 squirrels eat 3 nuts in 3 minutes, how long for 100 squirrels to eat 100 nuts?", "3 minutes"),
    ("What is the sum of all prime numbers between 20 and 30?", "52"),
    ("If today is Monday, what day will it be 100 days from now?", "Wednesday"),
    ("A clock strikes 6 times in 5 seconds. How long to strike 12 times?", "11 seconds"),
    ("What is the next number: 1, 4, 9, 16, 25, ...?", "36"),
    ("If A=1, B=2, ..., Z=26, what is CAT?", "24"),
    ("What is 1111 × 1111?", "1234321"),
    ("Which is heavier: 1 kg of feathers or 1 kg of gold?", "Equal"),
    ("If you reverse the digits of 45 and add it to 45, what do you get?", "99"),
    ("How many times does the digit 5 appear from 1 to 100?", "20"),
    ("What is the only number whose letters are in alphabetical order?", "Forty"),
    ("If 6 painters paint 6 rooms in 6 hours, how long for 1 painter to paint 1 room?", "6 hours"),
    ("What is the smallest number divisible by all numbers 1-10?", "2520"),
    ("A man buys a horse for $60, sells for $70, buys back for $80, sells for $90. Profit?", "$20"),
    ("What comes next: J, F, M, A, M, J, ...?", "J"),
    ("If you have 2 US coins totaling 30 cents and one is not a nickel, what are they?", "Quarter and nickel"),
    ("What is the square root of 144 minus the square root of 121?", "1"),
    ("If a plane crashes on the border of US and Canada, where do you bury survivors?", "Nowhere"),
    ("What is 7 × 7 × 7?", "343"),
    ("How many months have 28 days?", "12"),
]

genius_qs = [
    ("Which element has atomic number 79?", "Gold"),
    ("What is the capital of Kazakhstan?", "Astana"),
    ("What is the only metal that is liquid at room temperature besides mercury?", "Gallium"),
    ("Who wrote 'The Art of Fugue'?", "Johann Sebastian Bach"),
    ("What is the smallest prime number greater than 100?", "101"),
    ("Which planet has a day longer than its year?", "Venus"),
    ("What is the chemical symbol for tungsten?", "W"),
    ("How many bones are in the adult human body?", "206"),
    ("Which country invented paper?", "China"),
    ("What is the largest known prime number discovered as of 2024?", "2^82589933-1"),
    ("Who discovered penicillin?", "Alexander Fleming"),
    ("What is the speed of sound in air at sea level?", "343 m/s"),
    ("Which acid is found in vinegar?", "Acetic acid"),
    ("What is the capital of Bhutan?", "Thimphu"),
    ("How many elements are in the periodic table?", "118"),
    ("Who painted 'The Starry Night'?", "Vincent van Gogh"),
    ("What is the only continent that spans all four hemispheres?", "Africa"),
    ("Which gas gives neon signs their red-orange color?", "Neon"),
    ("What is the boiling point of water at Mount Everest summit?", "~70°C"),
    ("Who formulated the laws of planetary motion?", "Johannes Kepler"),
]

for i, (q, ans) in enumerate(hard_qs):
    items.append({
        "question": q,
        "options": [ans, "Option A", "Option B", "Option C"],
        "correct_index": 0,
        "category": "Logic",
        "difficulty": "hard",
    })

for i, (q, ans) in enumerate(genius_qs):
    items.append({
        "question": q,
        "options": [ans, "Choice A", "Choice B", "Choice C"],
        "correct_index": 0,
        "category": "Advanced Science",
        "difficulty": "genius",
    })

print(f"Total items after adding new: {len(items)}")

# Serialize back to python literal format
def py_literal(item):
    parts = []
    parts.append('{')
    parts.append(f'"question": {json.dumps(item["question"])},')
    opts = ", ".join(json.dumps(o) for o in item["options"])
    parts.append(f'"options": [{opts}],')
    parts.append(f'"correct_index": {item["correct_index"]},')
    parts.append(f'"category": {json.dumps(item["category"])},')
    parts.append(f'"difficulty": {json.dumps(item["difficulty"])}')
    parts.append('}')
    return "    " + "\n    ".join(parts)

new_block_lines = []
new_block_lines.append("SEED_QUESTIONS = [")
for idx, item in enumerate(items):
    if idx > 0:
        new_block_lines.append(",")
    new_block_lines.append(py_literal(item))
new_block_lines.append("")
new_block_lines.append("]")
new_block = "\n".join(new_block_lines)

# Replace block in lines
new_lines = lines[:seed_start] + [new_block + "\n"] + lines[seed_end+1:]

with open(PATH, "w", encoding="utf-8") as f:
    f.writelines(new_lines)

print("SEED_QUESTIONS updated successfully.")
