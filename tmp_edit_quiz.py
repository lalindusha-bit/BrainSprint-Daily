with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r') as f:
    content = f.read()

old = '''class QuizQuestion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    options_json: str
    correct_index: int
    category: str = "Science"'''

new = '''class QuizQuestion(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    question: str
    options_json: str
    correct_index: int
    category: str = "Science"
    difficulty: str = "easy"'''

if old in content:
    content = content.replace(old, new)
    with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'w') as f:
        f.write(content)
    print("Added difficulty to QuizQuestion model")
else:
    print("Old block not found for QuizQuestion")
