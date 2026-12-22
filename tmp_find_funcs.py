with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
    
for i, line in enumerate(lines):
    if line.strip().startswith('def '):
        print(f'{i+1:4d}: {line.strip()}')
    elif line.strip().startswith('class '):
        print(f'{i+1:4d}: {line.strip()}')
    elif 'SEED_QUESTIONS' in line:
        print(f'{i+1:4d}: {line.strip()}')