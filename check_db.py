import sqlite3

con = sqlite3.connect('D:/Projects/BrainSprint-Daily/backend/brainsprint.db')
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print('TABLES:', tables)
for t in tables:
    try:
        cur.execute(f'SELECT count(*) FROM {t}')
        counts = cur.fetchone()[0]
        print(f'{t}: {counts}')
    except Exception as e:
        print(f'{t}: ERR {e}')
if 'quizquestion' in tables:
    cur.execute('SELECT id, question, category, difficulty FROM quizquestion ORDER BY id')
    rows = cur.fetchall()
    print('DB question count:', len(rows))
    for row in rows:
        print(f'  [{row[0]}] {row[1][:70]} ({row[2]} / {row[3]})')
con.close()