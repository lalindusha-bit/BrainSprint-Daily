with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
# Show lines 455-465
for i in range(454, 466):
    print(f"{i+1}: {lines[i].rstrip()}")