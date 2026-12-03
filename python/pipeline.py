
import os, json
import pandas as pd
import pymysql
from sqlalchemy import create_engine, text

DB_URL = os.getenv("DB_URL", "mysql+pymysql://pca_user:pca_password@localhost:3306/port_inspection_analytics?charset=utf8mb4")

def engine():
    return create_engine(DB_URL, pool_pre_ping=True)

def clean_text(v):
    if pd.isna(v): return None
    s = str(v).strip()
    return s if s and s.lower() not in {"nan","none","null","(blank)"} else None

def run_pipeline(batch_size=1000):
    eng = engine()
    with eng.begin() as conn:
        pending = pd.read_sql(text("""
            SELECT staging_id, record_type, payload, source_label
            FROM staging_records WHERE processing_status='PENDING'
            ORDER BY staging_id LIMIT :n
        """), conn, params={"n": batch_size})
    if pending.empty:
        print("Aucun nouvel enregistrement à traiter.")
        return

    inspection_rows, mec_rows, issues = [], [], []
    for row in pending.to_dict("records"):
        try:
            p = row["payload"]
            if isinstance(p, str): p = json.loads(p)
            typ = row["record_type"]
            dum = clean_text(p.get("dum_number"))
            code = pd.to_numeric(p.get("bureau_code"), errors="coerce")
            if not dum:
                issues.append((row["staging_id"],typ,None,"dum_number","MISSING_DUM","N° DUM absent"))
                continue
            if pd.isna(code) or int(code) not in {411,401,602,309,300,301}:
                issues.append((row["staging_id"],typ,dum,"bureau_code","UNKNOWN_ZONE","Code bureau absent ou non référencé"))
                continue
            code = int(code)
            if typ == "INSPECTION":
                rec = {
                    "dum_number":dum,"bureau_code":code,
                    "sci_date":pd.to_datetime(p.get("sci_date"),errors="coerce"),
                    "received_date":pd.to_datetime(p.get("received_date"),errors="coerce"),
                    "transitaire":clean_text(p.get("transitaire")),
                    "product_1":clean_text(p.get("product_1")),"product_2":clean_text(p.get("product_2")),
                    "product_3":clean_text(p.get("product_3")),"status":clean_text(p.get("status")),
                    "first_inspection_date":pd.to_datetime(p.get("first_inspection_date"),errors="coerce"),
                    "last_inspection_date":pd.to_datetime(p.get("last_inspection_date"),errors="coerce"),
                    "sampling":clean_text(p.get("sampling")),
                    "laboratory_1":clean_text(p.get("laboratory_1")),"laboratory_2":clean_text(p.get("laboratory_2")),
                    "laboratory_3":clean_text(p.get("laboratory_3")),"inspector":clean_text(p.get("inspector")),
                    "zone":clean_text(p.get("zone")),"comments":clean_text(p.get("comments")),
                    "source_label":row["source_label"]
                }
                if rec["sampling"] == "Non" and any(rec[k] for k in ["laboratory_1","laboratory_2","laboratory_3"]):
                    issues.append((row["staging_id"],typ,dum,"laboratory","LAB_WITHOUT_SAMPLING","Laboratoire renseigné alors que prélèvement=Non"))
                if rec["sci_date"] is not pd.NaT and rec["received_date"] is not pd.NaT and pd.notna(rec["sci_date"]) and pd.notna(rec["received_date"]) and rec["received_date"] < rec["sci_date"]:
                    issues.append((row["staging_id"],typ,dum,"received_date","DATE_ORDER","Réception antérieure à la date SCI"))
                inspection_rows.append(rec)
            elif typ == "MEC":
                rec = {
                    "dum_number":dum,"bureau_code":code,
                    "sci_date":pd.to_datetime(p.get("sci_date"),errors="coerce"),
                    "received_date":pd.to_datetime(p.get("received_date"),errors="coerce"),
                    "transitaire":clean_text(p.get("transitaire")),"address":clean_text(p.get("address")),
                    "region":clean_text(p.get("region")),"ops_status":clean_text(p.get("ops_status")),
                    "operation_date":pd.to_datetime(p.get("operation_date"),errors="coerce"),
                    "sampling":clean_text(p.get("sampling")),"laboratory_1":clean_text(p.get("laboratory_1")),
                    "inspector":clean_text(p.get("inspector")),"mec_done":clean_text(p.get("mec_done")),
                    "pv_available":clean_text(p.get("pv_available")),"mci_agent":clean_text(p.get("mci_agent")),
                    "comments":clean_text(p.get("comments")),"source_label":row["source_label"]
                }
                mec_rows.append(rec)
        except Exception as e:
            issues.append((row["staging_id"],row["record_type"],None,"payload","PARSE_ERROR",str(e)[:240]))

    with eng.begin() as conn:
        if inspection_rows:
            df=pd.DataFrame(inspection_rows)
            df=df.drop_duplicates(subset=["dum_number"],keep="last")
            df.to_sql("fact_inspections",conn,if_exists="append",index=False,method="multi",chunksize=500)
        if mec_rows:
            df=pd.DataFrame(mec_rows).drop_duplicates(subset=["dum_number"],keep="last")
            df.to_sql("fact_mec",conn,if_exists="append",index=False,method="multi",chunksize=500)
        if issues:
            qdf=pd.DataFrame(issues,columns=["staging_id","record_type","dum_number","field_name","issue_code","issue_detail"])
            qdf.to_sql("data_quality_log",conn,if_exists="append",index=False,method="multi")
        ids=[int(x) for x in pending["staging_id"].tolist()]
        conn.execute(text("UPDATE staging_records SET processing_status='PROCESSED', processed_at=NOW() WHERE staging_id IN :ids".replace("IN :ids","IN ("+",".join(map(str,ids))+")")))
    print(f"Pipeline terminé : {len(inspection_rows)} inspections, {len(mec_rows)} MEC, {len(issues)} alertes qualité.")

if __name__ == "__main__":
    run_pipeline()
