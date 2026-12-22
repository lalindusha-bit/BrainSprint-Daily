import sqlite3, re

db_path = r"D:\Projects\BrainSprint-Daily\backend\brainsprint.db"
main_path = r"D:\Projects\BrainSprint-Daily\backend\main.py"

# 1) DB inspection
con = sqlite3.connect(db_path)
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print("TABLES:", tables)

counts = {}
for t in tables:
    try:
        cur.execute(f"SELECT count(*) FROM {t}")
        counts[t] = cur.fetchone()[0]
    except Exception as e:
        counts[t] = f"ERR {e}"
print("COUNTS:", counts)

if "quizquestion" in tables:
    cur.execute("SELECT id, question, category FROM quizquestion ORDER BY id")
    rows = cur.fetchall()
    print("DB question count:", len(rows))
    for row in rows:
        print(f"  [{row[0]}] {row[1][:60]} ({row[2]})")
else:
    print("No quizquestion table")
con.close()

# 2) Seed question count from main.py
src = open(main_path, encoding="utf-8").read()
start = src.index("SEED_QUESTIONS")
end = src.index("def get_session")
block = src[start:end]
print("SEED 'question\"' occurrences:", block.count('"question":'))
