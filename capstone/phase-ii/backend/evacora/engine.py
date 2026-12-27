"""Discrete abstract crowd simulator. No physical or emergency-use validity."""
from dataclasses import dataclass, asdict
from time import perf_counter
from heapq import heappush, heappop
import random, math
import networkx as nx
import numpy as np
from pydantic import BaseModel, Field, model_validator
from typing import Literal
Policy = Literal["shortest","risk","adaptive","gcn","ddqn"]
Cell = Literal["wall","floor","exit","accessible-exit","stairs"]
class Event(BaseModel):
    cell: int = Field(ge=0)
    tick: int = Field(ge=0,le=300)
class Layout(BaseModel):
    name: str = Field(min_length=1,max_length=80)
    width: int = Field(ge=5,le=40)
    height: int = Field(ge=5,le=30)
    cells: list[Cell]
    hazards: list[Event] = Field(default_factory=list,max_length=10)
    closures: list[Event] = Field(default_factory=list,max_length=10)
    @model_validator(mode="after")
    def check(self):
        if len(self.cells)!=self.width*self.height or "floor" not in self.cells or not any(c in ("exit","accessible-exit") for c in self.cells):
            raise ValueError("Grid requires matching dimensions, floor and exit")
        if any(e.cell>=len(self.cells) or self.cells[e.cell]=="wall" for e in self.hazards+self.closures):
            raise ValueError("Events must target walkable cells")
        return self
class Config(BaseModel):
    population: int = Field(default=70,ge=1,le=200)
    mobility: int = Field(default=15,ge=0,le=100)
    seed: int = Field(default=42,ge=0,le=2**31-1)
    max_ticks: int = Field(default=100,ge=10,le=300)
    policy: Policy = "gcn"
class Request(BaseModel):
    layout: Layout
    config: Config
def preset(name="campus"):
    w,h=20,14
    c=["floor"]*(w*h)
    def put(x,y,t): c[y*w+x]=t
    for y in range(h):
        for x in range(w):
            if x in (0,w-1) or y in (0,h-1): put(x,y,"wall")
    def row(y,doors):
        for x in range(1,w-1):
            if x not in doors: put(x,y,"wall")
    def col(x,lo,hi,doors=()):
        for y in range(lo,hi+1):
            if y not in doors: put(x,y,"wall")
    if name=="hospital":
        row(5,[3,8,12,16]);row(9,[3,8,12,16])
        for x in [5,10,14]: col(x,1,4);col(x,10,12)
    elif name=="office":
        row(4,[3,9,16]);row(10,[3,9,16]);col(10,5,9,[7,8]);col(6,1,3);col(13,11,12)
    else:
        row(5,[3,9,16]);row(9,[3,9,16]);col(6,1,4);col(13,1,4);col(6,10,12);col(13,10,12)
    put(0,7,"accessible-exit");put(w-1,7,"accessible-exit");put(9,0,"exit");put(9,1,"stairs");put(9,h-1,"accessible-exit")
    return Layout(name=name,width=w,height=h,cells=c,hazards=[Event(cell=7*w+(15 if name=="office" else 9),tick=10)],closures=[Event(cell=7*w+w-1,tick=25)])
@dataclass
class Agent:
    cell: int
    restricted: bool
    exposure: float=0.0
    moves: int=0
    wait: int=0
    exit_tick: int|None=None
class Simulation:
    def __init__(self,layout:Layout,config:Config,models=None):
        self.layout,self.config,self.models=layout,config,models
        self.cells=layout.cells;self.n=len(self.cells);self.tick=0
        self.graph=nx.Graph()
        self.graph.add_nodes_from(i for i,c in enumerate(self.cells) if c!="wall")
        for i in list(self.graph):
            for j in (i+1,i+layout.width):
                if j in self.graph and (j-i!=1 or i//layout.width==j//layout.width):self.graph.add_edge(i,j)
        self.adj=[list(self.graph[i]) if i in self.graph else [] for i in range(self.n)]
        self.exit=np.array([c in ("exit","accessible-exit") for c in self.cells])
        self.walk=np.array([c!="wall" for c in self.cells]);self.restricted_mask=np.array([c not in ("stairs","exit","wall") for c in self.cells])
        self.edge_index=np.array([(u,v) for u,v in self.graph.edges for u,v in ((u,v),(v,u))],dtype=np.int64).reshape(-1,2).T
        self.source_dist=[]
        for e in layout.hazards:
            d=np.full(self.n,np.inf)
            for i,x in nx.single_source_shortest_path_length(self.graph,e.cell).items():d[i]=x
            self.source_dist.append((e.tick,d))
        self.base_dist=np.full(self.n,1.)
        for i,x in nx.multi_source_dijkstra_path_length(self.graph,list(np.where(self.exit)[0])).items():self.base_dist[i]=min(x/30,1)
        r=random.Random(config.seed);floor=[i for i,c in enumerate(self.cells) if c=="floor"]
        self.agents=[];self.occupancy=np.zeros(self.n,dtype=np.int32)
        for _ in range(config.population):
            i=r.choice(floor);a=Agent(i,r.random()*100<config.mobility);self.agents.append(a);self.occupancy[i]+=1
        self.hazard=np.zeros(self.n,dtype=np.float32);self.blocked=np.zeros(self.n,dtype=bool);self.forecast=np.zeros(self.n,dtype=np.float32)
        self.history=[];self.actions=[];self.route_ms=0;self.route_calls=0;self.evacuated=0;self.done=False
        self.update_environment();self.record()
    def update_environment(self):
        self.hazard.fill(0)
        for start,dist in self.source_dist:
            if self.tick>=start:self.hazard=np.maximum(self.hazard,np.clip((self.tick-start+8-4*dist)/36,0,1)).astype(np.float32)
        self.blocked=self.hazard>=.95
        for e in self.layout.closures:
            if self.tick>=e.tick:self.blocked[e.cell]=True
    def features(self):
        occ=self.occupancy.astype(np.float32)
        neigh=np.array([sum(occ[j] for j in a)/max(1,len(a)) for a in self.adj],dtype=np.float32)
        return np.column_stack((occ/4,neigh/4,self.hazard,self.blocked.astype(float),self.base_dist,self.exit.astype(float),self.restricted_mask.astype(float),np.full(self.n,self.tick/self.config.max_ticks))).astype(np.float32)
    def field(self,policy,restricted):
        allowed=self.walk & ~self.blocked
        if restricted:allowed &= self.restricted_mask
        cost=np.ones(self.n)
        if policy!="shortest":cost+=7*self.hazard
        if policy in ("adaptive","gcn"):cost+=2.8*self.occupancy+1.5*self.occupancy*self.exit
        if policy=="gcn":cost+=4*self.forecast
        dist=np.full(self.n,np.inf);nxt=np.full(self.n,-1,dtype=int);heap=[]
        for i in np.where(self.exit & allowed)[0]:dist[i]=0;heappush(heap,(0,int(i)))
        while heap:
            d,u=heappop(heap)
            if d!=dist[u]:continue
            for v in self.adj[u]:
                nd=d+float(cost[u])
                if allowed[v] and nd<dist[v]:dist[v]=nd;nxt[v]=u;heappush(heap,(nd,v))
        return dist,nxt
    def state(self):
        live=self.config.population-self.evacuated
        return np.array([self.tick/self.config.max_ticks,live/self.config.population,min(2.,float(self.occupancy.max())/8),float(np.mean(self.occupancy>=2)),float(np.mean(self.hazard[self.walk])),float(np.mean(self.blocked[self.walk])),float(np.mean(self.forecast[self.walk])),self.evacuated/self.config.population],dtype=np.float32)
    def predict(self):
        if self.models is None: raise RuntimeError("Trained model required")
        self.forecast=self.models.predict(self)
    def step(self,override=None):
        if self.done:return
        p=override or self.config.policy
        # Choose on the current state before advancing, matching Gymnasium training.
        if p=="ddqn":
            if not self.actions or self.tick%4==0:
                self.predict();self.actions.append((self.tick+1,self.models.choose(self.state())))
            p=("shortest","risk","adaptive","gcn")[self.actions[-1][1]]
        self.tick+=1;self.update_environment()
        if p=="gcn" or (self.config.policy=="ddqn" and self.models):self.predict()
        if override is not None or self.config.policy!="ddqn":
            if not self.actions or self.actions[-1][1]!=("shortest","risk","adaptive","gcn").index(p):self.actions.append((self.tick,("shortest","risk","adaptive","gcn").index(p)))
        begin=perf_counter();fields=[self.field(p,False),self.field(p,True)];self.route_ms+=(perf_counter()-begin)*1000;self.route_calls+=2
        active=[(i,a) for i,a in enumerate(self.agents) if a.exit_tick is None];off=self.tick%max(1,len(active));active=active[off:]+active[:off]
        used=set();exits={}
        for i,a in active:
            u=a.cell;a.exposure+=float(self.hazard[u]);dist,nxt=fields[int(a.restricted)]
            if self.exit[u] and not self.blocked[u] and (not a.restricted or self.restricted_mask[u]) and exits.get(u,0)<2:
                a.exit_tick=self.tick;self.evacuated+=1;self.occupancy[u]-=1;exits[u]=exits.get(u,0)+1;continue
            v=int(nxt[u])
            if self.blocked[u]:
                eligible=[j for j in self.adj[u] if math.isfinite(dist[j])]
                v=min(eligible,key=lambda j:dist[j],default=-1)
            key=(min(u,v),max(u,v))
            if v>=0 and not self.blocked[v] and key not in used and self.occupancy[v]<4 and (not a.restricted or self.tick%2==i%2):
                self.occupancy[u]-=1;self.occupancy[v]+=1;a.cell=v;a.moves+=1;used.add(key)
            else:a.wait+=1
        self.done=self.evacuated==self.config.population or self.tick>=self.config.max_ticks;self.record()
    def record(self):
        self.history.append({"tick":self.tick,"evacuated":self.evacuated,"remaining":self.config.population-self.evacuated,"exposure":round(sum(a.exposure for a in self.agents)/self.config.population,5),"congested":int(np.sum(self.occupancy>=3))})
    def frame(self):
        return {"tick":self.tick,"agents":[{"id":i,"cell":a.cell,"restricted":a.restricted} for i,a in enumerate(self.agents) if a.exit_tick is None],"hazard":self.hazard.round(3).tolist(),"blocked":np.flatnonzero(self.blocked).tolist(),"forecast":self.forecast.round(3).tolist(),"observation":self.history[-1],"action":self.actions[-1][1] if self.actions else None}
    def metrics(self):
        n=self.config.population;times=[a.exit_tick for a in self.agents if a.exit_tick is not None];limited=[a for a in self.agents if a.restricted]
        return {"policy":self.config.policy,"seed":self.config.seed,"population":n,"evacuated":self.evacuated,"success_rate":100*self.evacuated/n,"completion_ticks":self.tick if self.evacuated==n else None,"elapsed_ticks":self.tick,"mean_exit_ticks":float(np.mean(times)) if times else None,"mean_exposure":sum(a.exposure for a in self.agents)/n,"mean_wait":sum(a.wait for a in self.agents)/n,"restricted_total":len(limited),"restricted_evacuated":sum(a.exit_tick is not None for a in limited),"mean_route_ms":self.route_ms/max(1,self.route_calls)}
    def run(self):
        while not self.done:self.step()
        return self.metrics()
    def export(self):return {"layout":self.layout.model_dump(),"config":self.config.model_dump(),"metrics":self.metrics(),"history":self.history,"actions":self.actions,"agents":[asdict(a) for a in self.agents],"model_provenance":getattr(self.models,"provenance",{}) if self.config.policy in ("gcn","ddqn") else {}}
