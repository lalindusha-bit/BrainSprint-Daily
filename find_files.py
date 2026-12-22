import os
for root, dirs, files in os.walk("D:/Projects/BrainSprint-Daily"):
    for f in files:
        if "test" in f.lower() or f.endswith(".py"):
            print(os.path.join(root, f))
