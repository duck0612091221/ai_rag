import pymysql

conn = pymysql.connect(host="127.0.0.1", port=3306, user="root", password="123456", database="ai_rag", charset="utf8mb4")
cur = conn.cursor()
cur.execute("SET FOREIGN_KEY_CHECKS=0")
for t in ["chunk", "document", "kb", "eval_run", "eval_sample", "eval_dataset"]:
    cur.execute(f"TRUNCATE TABLE {t}")
cur.execute("SET FOREIGN_KEY_CHECKS=1")
conn.commit()
print("reset done")
conn.close()
