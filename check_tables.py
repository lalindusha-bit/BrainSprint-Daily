import sqlite3

con = sqlite3.connect('D:/Projects/BrainSprint-Daily/backend/brainsprint.db')
cur = con.cursor()
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print('Tables:', tables)
for t in tables:
    cur.execute(f"PRAGMA table_info({t})")
    cols = cur.fetchall()
    print(f'\n{t} columns:')
    for c in cols:
        print(f'  {c}')
con.close()
