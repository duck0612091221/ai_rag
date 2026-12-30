import pymysql

conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456", database="ai_rag", charset="utf8mb4")
cur = conn.cursor()
cur.execute("SHOW TABLES")
tables = [r[0] for r in cur.fetchall()]
print("tables:", tables)
for t in ["kb", "document", "chunk"]:
    cur.execute(f"DESCRIBE {t}")
    print(f"\n{t}:")
    for row in cur.fetchall():
        print(" ", row[0], row[1])
conn.close()
