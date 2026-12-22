with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Print structure: find lines that start with key markers
for i, line in enumerate(lines):
    stripped = line.strip()
    # Find structural markers
    if stripped.startswith('SEED_QUESTIONS') or stripped.startswith('class ') or stripped.startswith('def ') or stripped.startswith('])') or stripped.startswith('['):
        print(f"{i+1}: {stripped}")