import re
with open(r"D:\Projects\BrainSprint-Daily\backend\main.py", "r", encoding="utf-8") as f:
    content = f.read()

# Count all occurrences of "question": in the file
question_count = content.count('"question":')
print(f"Total 'question': occurrences: {question_count}")

# Count by difficulty tier in SEED_QUESTIONS area
# Find difficulty tier assignments
difficulty_lines = [line for line in content.split('\n') if 'difficulty' in line and 'easy' in line]
easy_count = len([l for l in difficulty_lines if '"difficulty": "easy"' in l])
medium_count = len([l for l in difficulty_lines if '"difficulty": "medium"' in l])
hard_count = len([l for l in difficulty_lines if '"difficulty": "hard"' in l])
genius_count = len([l for l in difficulty_lines if '"difficulty": "genius"' in l])

print(f"\nDifficulty tier counts in seed questions:")
print(f"  Easy: {easy_count}")
print(f"  Medium: {medium_count}")
print(f"  Hard: {hard_count}")
print(f"  Genius: {genius_count}")

# Count questions with difficulty tags specifically (excluding model definition)
questions_with_difficulty = len([l for l in content.split('\n') if '"difficulty"' in l])
print(f"\nTotal lines with 'difficulty' key: {questions_with_difficulty}")