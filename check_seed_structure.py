with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()

for i in range(94, 135):
    print(f"{i+1}: {lines[i].rstrip()}")