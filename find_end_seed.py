with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

# Find the end of SEED_QUESTIONS
in_seed = False
for i in range(97, len(lines)):
    if lines[i].strip().startswith("SEED_QUESTIONS = ["):
        in_seed = True
        print(f"START at {i+1}")
    if in_seed and lines[i].strip() == "]":
        print(f"END at {i+1}: {lines[i].rstrip()}")
        break

# Now show a few lines after the end
for j in range(i+1, i+50):
    print(f"{j+1}: {lines[j].rstrip()}")