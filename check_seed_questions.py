import json
with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    content = f.read()

# Find the SEED_QUESTIONS section
start_idx = content.find("SEED_QUESTIONS = [")
if start_idx == -1:
    print("SEED_QUESTIONS not found")
    exit(1)

# Find the end of the block (next line with 'def ' or end of file)
end_idx = content.find("def ", start_idx)
if end_idx == -1:
    end_idx = len(content)
    
# Extract the block
block = content[start_idx:end_idx]

# Count how many questions have difficulty specified
lines = block.split('\n')
difficulty_count = 0
easy_count = 0
medium_count = 0
hard_count = 0
genius_count = 0

for line in lines:
    line = line.strip()
    if line.startswith('"question"') or line.startswith('"difficulty"'):
        if 'difficulty' in line:
            difficulty_count += 1
            if 'easy' in line:
                easy_count += 1
            elif 'medium' in line:
                medium_count += 1
            elif 'hard' in line:
                hard_count += 1
            elif 'genius' in line:
                genius_count += 1

print(f"Total questions with difficulty: {difficulty_count}")
print(f"Easy: {easy_count}, Medium: {medium_count}, Hard: {hard_count}, Genius: {genius_count}")

# Let's see the actual difficulty distribution
print("\nFirst 10 items:")
for i, line in enumerate(lines[:20]):
    if '"question"' in line or '"difficulty"' in line:
        print(f"  {i}: {line}")