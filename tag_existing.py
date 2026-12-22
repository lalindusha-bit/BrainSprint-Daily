import re

PATH = r"D:\Projects\BrainSprint-Daily\backend\main.py"

with open(PATH, "r", encoding="utf-8", errors="ignore") as f:
    content = f.read()

# Step 1: Insert difficulty for the first 100 existing questions (easy) 
# and next 50 (medium) in SEED_QUESTIONS
# Approach: find each '"category": "X",' line in SEED_QUESTIONS block and
# insert a difficulty line before it, based on the count of category lines seen.

start_idx = content.find("SEED_QUESTIONS = [")
end_idx = content.find("\n]", start_idx)

if start_idx == -1 or end_idx == -1:
    raise Exception("Could not find SEED_QUESTIONS block")

block = content[start_idx:end_idx]

# Count category lines
cat_lines = re.findall(r'^\s*"category": ".*",$', block, re.M)
print(f"Found {len(cat_lines)} category lines in SEED_QUESTIONS")

# Now process line by line within the block
lines = block.split('\n')
new_lines = []
cat_count = 0
for line in lines:
    if re.match(r'^\s*"category":', line):
        cat_count += 1
        if cat_count <= 100:
            # easy
            indent = line[:len(line) - len(line.lstrip())]
            new_lines.append(f'{indent}"difficulty": "easy",')
        else:
            # medium
            indent = line[:len(line) - len(line.lstrip())]
            new_lines.append(f'{indent}"difficulty": "medium",')
    new_lines.append(line)

block_new = '\n'.join(new_lines)

content = content[:start_idx] + block_new + content[end_idx:]

with open(PATH, "w", encoding="utf-8") as f:
    f.write(content)

print("Difficulty tags inserted for existing questions")
