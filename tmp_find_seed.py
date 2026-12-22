with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
    
start = None
end = None
for i, line in enumerate(lines):
    if 'SEED_QUESTIONS = [' in line:
        start = i
    if ']' in line and start is not None and 'SEED_QUESTIONS' in ''.join(lines[max(0, i-5):i+5]):
        end = i
        break

if start is not None and end is not None:
    block = lines[start:end+1]
    print(f"SEED_QUESTIONS block: {len(block)} lines")
    for i, line in enumerate(block):
        print(f'{start+i+1:4d}: {line.rstrip()}')
else:
    print("SEED_QUESTIONS not found")