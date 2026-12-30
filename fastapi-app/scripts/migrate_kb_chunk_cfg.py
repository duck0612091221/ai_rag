import pymysql

conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456", database="ai_rag", charset="utf8mb4")
cur = conn.cursor()

for col in ["chunk_parent_tokens", "chunk_child_tokens", "chunk_overlap_tokens"]:
    cur.execute(f"SHOW COLUMNS FROM kb LIKE '{col}'")
    if not cur.fetchone():
        cur.execute(f"ALTER TABLE kb ADD COLUMN {col} INT NULL")
        print(f"column {col} added")
    else:
        print(f"column {col} exists")

conn.commit()
conn.close()
