from pathlib import Path
import csv,io,json
from typing import Annotated
from fastapi import FastAPI,HTTPException,Query
from fastapi.responses import FileResponse,Response
from pydantic import BaseModel,Field,StrictInt
from rounding import Line,check,fixture,SCENARIOS

ROOT=Path(__file__).resolve().parent
app=FastAPI(title="Monetary Rounding Evidence Lab",version="1.0")
class Entry(BaseModel):
    key:str=Field(min_length=1,max_length=80)
    cents:StrictInt
    low:StrictInt|None=None
    high:StrictInt|None=None
class Review(BaseModel):
    lines:list[Entry]=Field(max_length=200)
    batch_cents:StrictInt
    expected_keys:list[str]=Field(min_length=1,max_length=200)

@app.get("/")
def home(): return FileResponse(ROOT/"index.html")
@app.get("/style.css")
def style(): return FileResponse(ROOT/"style.css",media_type="text/css")
@app.get("/ui.js")
def script(): return FileResponse(ROOT/"ui.js",media_type="text/javascript")
@app.get("/api/benchmark")
def benchmark(): return json.loads((ROOT/"benchmark.json").read_text())
@app.get("/api/fixture")
def example(scenario:str="valid",seed:Annotated[int,Query(ge=0,le=10000)]=0,index:Annotated[int,Query(ge=0,le=10000)]=0):
    if scenario not in SCENARIOS: raise HTTPException(422,"Unknown scenario")
    return fixture(seed,index,scenario)
def run(review):
    try: return check([Line(**x.model_dump()) for x in review.lines],review.batch_cents,review.expected_keys)
    except ValueError as e: raise HTTPException(422,str(e))
@app.post("/api/reconcile")
def reconcile(review:Review): return run(review)
@app.post("/api/export")
def export(review:Review):
    result=run(review)
    out=io.StringIO(); w=csv.writer(out)
    w.writerow(["key","display cents","rounding low ticks","rounding high ticks","reference low","reference high","intersection low","intersection high","status"])
    for x in result["lines"]:
        key=x["key"]
        if key.lstrip().startswith(("=","+","-","@")) or key.startswith(("\t","\r","\n")): key="'"+key
        w.writerow([key,x["display_cents"],*x["rounding_cell"],*(x["reference_ticks"] or ["",""]),*(x["intersection"] or ["",""]),result["status"]])
    return Response(out.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=rounding-review.csv"})
