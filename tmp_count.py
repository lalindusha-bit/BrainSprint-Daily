with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r', encoding='utf-8') as f:
    text = f.read()
print("Occurrences of \"question\":", text.count('"question"'))
print("Occurrences of SEED_QUESTIONS:", text.count('SEED_QUESTIONS'))
# count lines with "\"category\""
print("Occurrences of \"category\":", text.count('"category"'))
