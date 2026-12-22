import ast
with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r', encoding='utf-8') as f:
    text = f.read()
tree = ast.parse(text)

# Find QuizQuestion and User classes
for node in ast.walk(tree):
    if isinstance(node, ast.ClassDef) and node.name == 'QuizQuestion':
        fields = []
        for item in node.body:
            if isinstance(item, ast.AnnAssign):
                fields.append((item.target.id, ast.unparse(item.annotation) if hasattr(ast, 'unparse') else str(item.annotation)))
        print(f"QuizQuestion fields: {fields}")
    if isinstance(node, ast.ClassDef) and node.name == 'User':
        fields = []
        for item in node.body:
            if isinstance(item, ast.AnnAssign):
                fields.append((item.target.id, ast.unparse(item.annotation) if hasattr(ast, 'unparse') else str(item.annotation)))
        print(f"User fields: {fields}")