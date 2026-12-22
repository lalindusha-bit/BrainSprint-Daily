with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'r') as f:
    content = f.read()

old = '''class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    telegram_id: str = Field(unique=True, index=True)
    username: str = "player"
    streak: int = 0
    best_streak: int = 0
    last_played_date: Optional[str] = None
    total_score: int = 0
    coins: int = 0
    hints_left: int = 1
    streak_freezes: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())'''

new = '''class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    telegram_id: str = Field(unique=True, index=True)
    username: str = "player"
    streak: int = 0
    best_streak: int = 0
    last_played_date: Optional[str] = None
    total_score: int = 0
    coins: int = 0
    hints_left: int = 1
    streak_freezes: int = 0
    brain_iq: int = 100
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())'''

if old in content:
    content = content.replace(old, new)
    with open('D:/Projects/BrainSprint-Daily/backend/main.py', 'w') as f:
        f.write(content)
    print("Added brain_iq to User model")
else:
    print("Old block not found for User")
