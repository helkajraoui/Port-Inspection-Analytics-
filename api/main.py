
import os, json
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy import create_engine, text
from python.pipeline import run_pipeline

DB_URL=os.getenv("DB_URL","mysql+pymysql://pca_user:pca_password@localhost:3306/port_inspection_analytics?charset=utf8mb4")
engine=create_engine(DB_URL,pool_pre_ping=True)
app=FastAPI(title="Port Inspection Analytics API",version="1.0.0")

class Inspection(BaseModel):
    dum_number:str
    bureau_code:int
    sci_date:Optional[str]=None
    received_date:Optional[str]=None
    transitaire:Optional[str]=None
    product_1:Optional[str]=None
    product_2:Optional[str]=None
    product_3:Optional[str]=None
    status:Optional[str]=None
    first_inspection_date:Optional[str]=None
    last_inspection_date:Optional[str]=None
    sampling:Optional[str]=None
    laboratory_1:Optional[str]=None
    laboratory_2:Optional[str]=None
    laboratory_3:Optional[str]=None
    inspector:Optional[str]=None
    zone:Optional[str]=None
    comments:Optional[str]=None

class MEC(BaseModel):
    dum_number:str
    bureau_code:int
    sci_date:Optional[str]=None
    received_date:Optional[str]=None
    transitaire:Optional[str]=None
    address:Optional[str]=None
    region:Optional[str]=None
    ops_status:Optional[str]=None
    operation_date:Optional[str]=None
    sampling:Optional[str]=None
    laboratory_1:Optional[str]=None
    inspector:Optional[str]=None
    mec_done:Optional[str]=None
    pv_available:Optional[str]=None
    mci_agent:Optional[str]=None
    comments:Optional[str]=None

def enqueue(record_type,payload):
    with engine.begin() as c:
        result=c.execute(text("""INSERT INTO staging_records(record_type,payload,source_label)
                                 VALUES (:t,:p,'CLIENT_API')"""),
                         {"t":record_type,"p":json.dumps(payload,ensure_ascii=False)})
        return result.lastrowid

@app.get("/health")
def health(): return {"status":"ok","service":"Port Inspection Analytics"}

@app.post("/api/inspections",status_code=202)
def add_inspection(item:Inspection, background_tasks:BackgroundTasks):
    sid=enqueue("INSPECTION",item.model_dump(exclude_none=True))
    background_tasks.add_task(run_pipeline)
    return {"message":"Dossier reçu dans MySQL ; traitement pandas déclenché","staging_id":sid,"processing":"PENDING puis PROCESSED après validation"}

@app.post("/api/mec",status_code=202)
def add_mec(item:MEC, background_tasks:BackgroundTasks):
    sid=enqueue("MEC",item.model_dump(exclude_none=True))
    background_tasks.add_task(run_pipeline)
    return {"message":"Dossier MEC reçu dans MySQL ; traitement pandas déclenché","staging_id":sid,"processing":"PENDING puis PROCESSED après validation"}
