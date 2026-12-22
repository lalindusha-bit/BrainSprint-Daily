import re

PATH = r"D:\Projects\BrainSprint-Daily\backend\main.py"
with open(PATH, "r", encoding="utf-8", errors="ignore") as f:
    c = f.read()

checks = {
    "brain_iq in User model": "brain_iq: int = 100" in c,
    "QuizQuestion difficulty field": 'difficulty: str = "easy"' in c,
    "init_db passes difficulty": "difficulty=item.get" in c,
    "get_daily_questions new signature": "def get_daily_questions(session: Session, target_date: date, brain_iq: int = 100)" in c,
    "adaptive weights easy<125": '"easy": 0.6' in c or "0.6" in c,
    "endpoint passes brain_iq": "get_daily_questions(session, today, user.brain_iq)" in c,
    "num easy tags": len(re.findall(r'"difficulty": "easy"', c)),
    "num medium tags": len(re.findall(r'"difficulty": "medium"', c)),
    "num hard tags": len(re.findall(r'"difficulty": "hard"', c)),
    "num genius tags": len(re.findall(r'"difficulty": "genius"', c)),
}

for k, v in checks.items():
    print(f"{k}: {v}")