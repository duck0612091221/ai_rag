import pymysql

conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456", database="ai_rag", charset="utf8mb4")
cur = conn.cursor()
cur.execute("SHOW COLUMNS FROM eval_run LIKE 'detail'")
if not cur.fetchone():
    cur.execute("ALTER TABLE eval_run ADD COLUMN detail JSON NULL")
    print("column detail added")
else:
    print("column detail exists")
conn.commit()
conn.close()
