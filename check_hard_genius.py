with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    lines = f.readlines()
    
# Show lines after 400 to see if hard/genius appended
for i in range(400, 520):
    print(f"{i+1}: {lines[i].rstrip()}")