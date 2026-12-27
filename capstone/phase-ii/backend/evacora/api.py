from contextlib import asynccontextmanager
from pathlib import Path
import asyncio,json,time
from functools import lru_cache
from fastapi import FastAPI,HTTPException,WebSocket,WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from .engine import Layout,Config,Request,Simulation,preset
from .models import Models,ARTIFACTS
from .db import Database
POLICIES=["shortest","risk","adaptive","gcn","ddqn"]
@lru_cache
def trained():return Models()
class Experiment(Request):
    trials:int=Field(default=3,ge=1,le=10)
    all_presets:bool=False
def create_app(db=None):
    database=db or Database()
    @asynccontextmanager
    async def lifespan(app):
        database.init();trained();yield
    app=FastAPI(title="Evacora Phase II API",version="2.0.0",lifespan=lifespan)
    @app.get("/api/health")
    def health():return {"status":"ok","database":"postgresql" if database.postgres else "sqlite","models":["GCN","Double DQN"],"simulation":"server-side"}
    @app.get("/api/presets")
    def presets():return [preset(n).model_dump() for n in ("campus","hospital","office")]
    @app.get("/api/layouts")
    def layouts():return database.layouts()
    @app.post("/api/layouts",status_code=201)
    def save_layout(layout:Layout):return {"id":database.save_layout(layout.model_dump())}
    @app.post("/api/runs",status_code=201)
    def run(req:Request):
        s=Simulation(req.layout,req.config,trained());s.run();data=s.export();return {"id":database.save_run(data),**data}
    @app.get("/api/runs")
    def runs():return database.runs()
    @app.get("/api/runs/{id}")
    def detail(id:str):
        r=database.run(id)
        if r is None:raise HTTPException(404,"Unknown run")
        return r
    @app.websocket("/ws/simulate")
    async def stream(ws:WebSocket):
        await ws.accept()
        try:
            req=Request.model_validate(await ws.receive_json());s=Simulation(req.layout,req.config,trained());await ws.send_json({"type":"frame",**s.frame()})
            while not s.done:
                s.step();await ws.send_json({"type":"frame",**s.frame()});await asyncio.sleep(.045)
            data=s.export();id=database.save_run(data);await ws.send_json({"type":"complete","id":id,"metrics":data["metrics"],"history":data["history"],"actions":data["actions"]});await ws.close()
        except WebSocketDisconnect:return
        except Exception as e:
            try:await ws.send_json({"type":"error","message":str(e)[:300]});await ws.close(code=1011)
            except Exception:pass
    @app.get("/api/research")
    def research():
        return {"training":json.loads((ARTIFACTS/"training.json").read_text()),"benchmark":json.loads((ARTIFACTS/"benchmark.json").read_text())}
    @app.post("/api/experiments",status_code=201)
    def experiment(req:Experiment):
        if req.config.seed+req.trials-1>2**31-1:raise HTTPException(422,"Seed range too large")
        layouts=[preset(n) for n in ("campus","hospital","office")] if req.all_presets else [req.layout];rows=[]
        for layout in layouts:
            for seed in range(req.config.seed,req.config.seed+req.trials):
                for policy in POLICIES:
                    config=req.config.model_copy(update={"seed":seed,"policy":policy});s=Simulation(layout,config,trained());start=time.perf_counter();r=s.run();rows.append({"layout":layout.name,**r,"wall_ms":(time.perf_counter()-start)*1000})
        summary=[]
        for p in POLICIES:
            group=[r for r in rows if r["policy"]==p];completed=[r["completion_ticks"] for r in group if r["completion_ticks"] is not None]
            summary.append({"policy":p,"runs":len(group),"fully_completed":len(completed),**{k:sum(r[k] for r in group)/len(group) for k in ("success_rate","mean_exposure","mean_wait")},"mean_completion_ticks":sum(completed)/len(completed) if completed else None,"mean_wall_ms":sum(r["wall_ms"] for r in group)/len(group)})
        data={"design":{"config":req.config.model_dump(),"trials":req.trials,"layouts":[x.model_dump() for x in layouts],"paired":True},"summary":summary,"rows":rows};return {"id":database.save_experiment(data),**data}
    @app.get("/api/experiments")
    def experiments():return database.experiments()
    @app.get("/api/experiments/{id}")
    def get_experiment(id:str):
        r=database.experiment(id)
        if r is None:raise HTTPException(404,"Unknown experiment")
        return r
    dist=Path(__file__).resolve().parents[2]/"frontend"/"dist"
    if dist.exists():app.mount("/",StaticFiles(directory=dist,html=True),name="ui")
    return app
app=create_app()
