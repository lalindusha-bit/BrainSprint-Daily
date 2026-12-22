with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
# Show lines after 129 to see what's added
for i in range(129, 400):
    print(f"{i+1}: {lines[i].rstrip()}")