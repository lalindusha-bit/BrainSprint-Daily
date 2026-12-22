with open(r"D:\Projects\BrainSprint-Daily\backend\main.py.bak", "r", encoding="utf-8") as f:
    content = f.read()

# Count '"question":' occurrences
qcount = content.count('"question":')
print(f"Original seed question count (in backup): {qcount}")

# Count difficulty occurrences in current broken main.py
with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    content2 = f.read()

qcount2 = content2.count('"question":')
print(f"Current main.py 'question' count: {qcount2}")

# Count difficulty tiers in current main.py (lines containing '"difficulty": "X"')
easy = content2.count('"difficulty": "easy"')
medium = content2.count('"difficulty": "medium"')
hard = content2.count('"difficulty": "hard"')
genius = content2.count('"difficulty": "genius"')
print(f"Difficulty counts in current main.py: easy={easy}, medium={medium}, hard={hard}, genius={genius}")
print(f"Total with difficulty: {easy+medium+hard+genius}")