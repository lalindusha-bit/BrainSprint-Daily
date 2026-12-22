from pathlib import Path

path = Path("D:/Projects/BrainSprint-Daily/backend/main.py")
text = path.read_text(encoding="utf-8")

# 1) Update init_db to store difficulty
old_init = '''            for item in SEED_QUESTIONS:
                session.add(
                    QuizQuestion(
                        question=item["question"],
                        options_json=json.dumps(item["options"]),
                        correct_index=item["correct_index"],
                        category=item["category"],
                    )
                )'''
new_init = '''            for item in SEED_QUESTIONS:
                session.add(
                    QuizQuestion(
                        question=item["question"],
                        options_json=json.dumps(item["options"]),
                        correct_index=item["correct_index"],
                        category=item["category"],
                        difficulty=item["difficulty"],
                    )
                )'''
if old_init not in text:
    print("init block not found")
else:
    text = text.replace(old_init, new_init)
    print("init updated")

# 2) Replace get_daily_questions with adaptive version
old_get = '''def get_daily_questions(session: Session, target_date: date) -> List[QuizQuestion]:
    all_questions = list(session.exec(select(QuizQuestion)).all())
    if len(all_questions) <= 5:
        return all_questions
    day_index = target_date.toordinal() % 30
    start = (day_index * 5) % len(all_questions)
    end = start + 5
    if end <= len(all_questions):
        return all_questions[start:end]
    else:
        return all_questions[start:] + all_questions[:end - len(all_questions)]'''
new_get = '''def get_daily_questions(session: Session, target_date: date, brain_iq: int = 100) -> List[QuizQuestion]:
    all_questions = list(session.exec(select(QuizQuestion)).all())
    if len(all_questions) <= 5:
        return all_questions
    # Determine allowed difficulties based on brain_iq
    if brain_iq < 125:
        allowed = {"easy", "medium"}
    elif brain_iq < 140:
        allowed = {"medium", "hard"}
    else:
        allowed = {"hard", "genius"}
    day_index = target_date.toordinal() % 30
    start = (day_index * 5) % len(all_questions)
    end = start + 5
    selected = []
    if end <= len(all_questions):
        selected = all_questions[start:end]
    else:
        selected = all_questions[start:] + all_questions[:end - len(all_questions)]
    # Filter by allowed difficulty, but ensure we keep the same 5-question window size
    filtered = [q for q in selected if q.difficulty in allowed]
    if len(filtered) >= 5:
        return filtered[:5]
    # If not enough in this window, relax: allow any difficulty but prefer allowed
    if len(filtered) > 0:
        # pad with remaining allowed questions (without repeating)
        pool = [q for q in all_questions if q.difficulty in allowed and q not in filtered]
        for q in pool[: 5 - len(filtered)]:
            filtered.append(q)
        return filtered[:5]
    # If none allowed at all, return first 5 (fallback)
    return selected[:5]'''
if old_get not in text:
    print("get_daily_questions block not found")
else:
    text = text.replace(old_get, new_get)
    print("get_daily_questions updated")

# 3) Update call sites to pass brain_iq
# There are two: in get_daily_quiz (questions = get_daily_questions(session, today)) and in submit_quiz
text = text.replace(
    "questions = get_daily_questions(session, today)",
    "questions = get_daily_questions(session, today, user.brain_iq)"
)

path.write_text(text, encoding="utf-8")
print("Done")