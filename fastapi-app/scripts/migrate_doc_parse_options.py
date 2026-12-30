import pymysql

conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456", database="ai_rag", charset="utf8mb4")
cur = conn.cursor()

cur.execute("SHOW COLUMNS FROM document LIKE 'parse_options'")
if not cur.fetchone():
    cur.execute("ALTER TABLE document ADD COLUMN parse_options JSON NULL")
    print("column parse_options added")
else:
    print("column parse_options exists")

conn.commit()
conn.close()
