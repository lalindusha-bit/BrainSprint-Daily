with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
# Show lines after 520 to see if hard/genius appended
for i in range(520, 620):
    print(f"{i+1}: {lines[i].rstrip()}")