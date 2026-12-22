import ast
with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r', encoding='utf-8') as f:
    text = f.read()
try:
    ast.parse(text)
    print("SYNTAX OK")
except SyntaxError as e:
    print("SYNTAX ERROR:", e)
count = text.count('"question"')
print("Question count:", count)