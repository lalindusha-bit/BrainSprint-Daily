with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
for i, line in enumerate(lines):
    if "457" in line or "difficulty" in line:
        print(f"{i+1}: {line.strip()}")