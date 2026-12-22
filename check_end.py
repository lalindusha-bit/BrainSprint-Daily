import re
with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r', encoding='utf-8', errors='replace') as f:
    lines = f.readlines()
# Find the end of SEED_QUESTIONS list
start = None
for i, line in enumerate(lines):
    if 'SEED_QUESTIONS = [' in line:
        start = i
        break
print(f"SEED_QUESTIONS starts at line {start+1}")
# Find closing bracket
for i in range(start, len(lines)):
    if lines[i].strip() == ']':
        print(f"SEED_QUESTIONS ends at line {i+1}")
        print("Last 5 lines before end:")
        for j in range(max(0, i-5), i):
            print(f"{j+1}: {lines[j].rstrip()}")
        break
