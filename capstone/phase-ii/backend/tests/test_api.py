import os
import pytest
from fastapi.testclient import TestClient
from evacora.db import Database
from evacora.api import create_app
@pytest.fixture
def client(tmp_path):
    d=Database(os.getenv("TEST_DATABASE_URL") or "sqlite:///"+str(tmp_path/"test.db"))
    with TestClient(create_app(d)) as c:yield c
def request(c):return {"layout":c.get("/api/presets").json()[0],"config":{"population":10,"mobility":20,"seed":79,"max_ticks":15,"policy":"gcn"}}
def test_health(client):
    j=client.get("/api/health").json();assert j["status"]=="ok" and j["models"]==["GCN","Double DQN"]
def test_validation(client):
    r=request(client);r["layout"]["cells"]=[];assert client.post("/api/runs",json=r).status_code==422
def test_layout_saved(client):
    l=request(client)["layout"];r=client.post("/api/layouts",json=l);assert r.status_code==201;assert any(x["id"]==r.json()["id"] for x in client.get("/api/layouts").json())
def test_run_persisted(client):
    r=client.post("/api/runs",json=request(client));assert r.status_code==201
    j=r.json();assert j["metrics"]["population"]==10;assert client.get("/api/runs/"+j["id"]).json()["metrics"]==j["metrics"];assert any(x["id"]==j["id"] for x in client.get("/api/runs").json())
def test_ws(client):
    with client.websocket_connect("/ws/simulate") as ws:
        ws.send_json(request(client));data=ws.receive_json();assert data["type"]=="frame" and data["tick"]==0
        last=0
        while data["type"]=="frame":
            assert data["tick"]>=last and data["observation"]["evacuated"]+data["observation"]["remaining"]==10
            last=data["tick"];data=ws.receive_json()
        assert data["type"]=="complete" and client.get("/api/runs/"+data["id"]).status_code==200
def test_experiment_persisted(client):
    r=client.post("/api/experiments",json={**request(client),"trials":1});assert r.status_code==201
    j=r.json();assert len(j["rows"])==5 and len(j["summary"])==5;assert client.get("/api/experiments/"+j["id"]).json()["rows"]==j["rows"];assert any(x["id"]==j["id"] for x in client.get("/api/experiments").json())
def test_research(client):
    r=client.get("/api/research").json();assert len(r["benchmark"]["rows"])==120 and r["training"]["dataset"]["test_graphs"]>0
def test_missing(client):assert client.get("/api/runs/invalid").status_code==404
