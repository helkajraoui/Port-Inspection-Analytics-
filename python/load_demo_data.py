
import os, json
from sqlalchemy import create_engine, text
DB_URL=os.getenv("DB_URL","mysql+pymysql://pca_user:pca_password@localhost:3306/port_inspection_analytics?charset=utf8mb4")
engine=create_engine(DB_URL,pool_pre_ping=True)
def load(path, record_type):
    rows=[]
    with open(path,encoding="utf-8") as f:
        for line in f:
            p=json.loads(line)
            rows.append({"record_type":record_type,"payload":json.dumps(p,ensure_ascii=False),"source_label":"SYNTHETIC_DEMO"})
    with engine.begin() as c:
        c.execute(text("""INSERT INTO staging_records(record_type,payload,source_label)
                          VALUES (:record_type,:payload,:source_label)"""),rows)
    print(f"{len(rows)} lignes chargées : {record_type}")
if __name__=="__main__":
    root=os.path.join(os.path.dirname(__file__),"..","data")
    load(os.path.join(root,"demo_inspections.jsonl"),"INSPECTION")
    load(os.path.join(root,"demo_mec.jsonl"),"MEC")
