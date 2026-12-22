import sqlite3

con = sqlite3.connect('D:/Projects/BrainSprint-Daily/backend/brainsprint.db')
cur = con.cursor()
cur.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='quizquestion'")
print(cur.fetchone()[0])
con.close()