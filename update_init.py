import re

with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    content = f.read()

# Let's check init_db
old_init_db = """def init_db():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        existing_count = len(session.exec(select(QuizQuestion)).all())
        if existing_count == 0:
            for item in SEED_QUESTIONS:
                session.add(
                    QuizQuestion(
                        question=item["question"],
                        options_json=json.dumps(item["options"]),
                        correct_index=item["correct_index"],
                        category=item["category"],
                    )
                )
            session.commit()"""

new_init_db = """def init_db():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        existing_count = len(session.exec(select(QuizQuestion)).all())
        if existing_count == 0:
            for item in SEED_QUESTIONS:
                session.add(
                    QuizQuestion(
                        question=item["question"],
                        options_json=json.dumps(item["options"]),
                        correct_index=item["correct_index"],
                        category=item["category"],
                        difficulty=item.get("difficulty", "easy"),
                    )
                )
            session.commit()"""

if old_init_db in content:
    content = content.replace(old_init_db, new_init_db)
    print("Updated init_db successfully.")
else:
    print("Could not find exact init_db to replace.")

with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "w", encoding="utf-8") as f:
    f.write(content)
