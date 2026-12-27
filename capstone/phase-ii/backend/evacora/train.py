"""Reproducible model training and held-out simulation evaluation."""
import argparse, csv, json, random, time
from collections import deque
import numpy as np
import torch
from torch import nn
from torch_geometric.data import Data
from torch_geometric.loader import DataLoader
import gymnasium as gym
from gymnasium import spaces
from .engine import Simulation,Config,preset
from .models import Models,QNetwork,ARTIFACTS
LAYOUTS=["campus","hospital","office"]
ACTIONS=["shortest","risk","adaptive","gcn"]
def save_json(path,obj):path.write_text(json.dumps(obj,indent=2))
def make_data(seeds):
    result=[]
    for seed in seeds:
        for name in LAYOUTS:
            rng=random.Random(seed);s=Simulation(preset(name),Config(policy="adaptive",seed=seed,population=rng.randint(45,95),mobility=rng.randint(5,30),max_ticks=80))
            snapshots=[]
            while not s.done:
                snapshots.append((s.features(),s.occupancy.copy()));s.step()
            snapshots.append((s.features(),s.occupancy.copy()))
            for t in range(0,len(snapshots)-3,3):
                x,occ=snapshots[t];target=np.clip(snapshots[t+3][1]/4,0,1).astype(np.float32)
                result.append(Data(x=torch.from_numpy(x),edge_index=torch.from_numpy(s.edge_index),y=torch.from_numpy(target),mask=torch.from_numpy(s.walk),persistence=torch.from_numpy(np.clip(occ/4,0,1).astype(np.float32))))
    return result
def eval_gcn(model,data):
    model.eval();errs=[];base=[];positive=[]
    with torch.no_grad():
        for d in DataLoader(data,batch_size=16):
            p=model(d.x,d.edge_index);errs.append((p[d.mask]-d.y[d.mask]).abs().numpy());base.append((d.persistence[d.mask]-d.y[d.mask]).abs().numpy())
            m=d.mask & (d.y>=.5)
            if m.any():positive.append((p[m]-d.y[m]).abs().numpy())
    return {"mae":float(np.concatenate(errs).mean()),"persistence_mae":float(np.concatenate(base).mean()),"congested_node_mae":float(np.concatenate(positive).mean()) if positive else None,"walkable_nodes":sum(len(e) for e in errs)}
class RoutingEnv(gym.Env):
    """Action selects a routing strategy for the next four model ticks."""
    def __init__(self,models):
        super().__init__();self.models=models;self.action_space=spaces.Discrete(4);self.observation_space=spaces.Box(0,2,(8,),np.float32);self.sim=None
    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        name=LAYOUTS[int(self.np_random.integers(3))]
        pop=int(self.np_random.integers(45,90));mob=int(self.np_random.integers(5,31))
        self.sim=Simulation(preset(name),Config(policy="ddqn",seed=int(self.np_random.integers(2**31-1)) if seed is None else seed,population=pop,mobility=mob,max_ticks=80),self.models)
        self.sim.predict();return self.sim.state(),{}
    def step(self,action):
        s=self.sim;old=s.evacuated;oldexp=sum(a.exposure for a in s.agents);oldwait=sum(a.wait for a in s.agents)
        for _ in range(4):
            if s.done:break
            s.step(ACTIONS[int(action)])
        s.predict();n=s.config.population
        reward=(s.evacuated-old)*8/n-(sum(a.exposure for a in s.agents)-oldexp)*1.5/n-(sum(a.wait for a in s.agents)-oldwait)*.12/n-.025
        terminated=s.evacuated==n;truncated=s.done and not terminated
        if truncated:reward-=3*(n-s.evacuated)/n
        return s.state(),float(reward),terminated,truncated,{}
def train(epochs=12,episodes=80):
    ARTIFACTS.mkdir(exist_ok=True);torch.manual_seed(2026);random.seed(2026);np.random.seed(2026)
    models=Models(load=False);train_data=make_data(range(100,112));val=make_data(range(500,504));test=make_data(range(1000,1004))
    opt=torch.optim.Adam(models.gcn.parameters(),lr=.004);logs=[];best=float("inf")
    for ep in range(epochs):
        models.gcn.train();losses=[]
        for d in DataLoader(train_data,batch_size=12,shuffle=True):
            p=models.gcn(d.x,d.edge_index);err=(p[d.mask]-d.y[d.mask])**2;weight=1+5*d.y[d.mask];loss=(weight*err).mean()
            opt.zero_grad();loss.backward();opt.step();losses.append(loss.item())
        v=eval_gcn(models.gcn,val);logs.append({"epoch":ep+1,"weighted_mse":float(np.mean(losses)),**v})
        if v["mae"]<best:best=v["mae"];torch.save(models.gcn.state_dict(),ARTIFACTS/"gcn.pt")
        print("GCN",ep+1,"validation MAE",round(v["mae"],5),flush=True)
    models.gcn.load_state_dict(torch.load(ARTIFACTS/"gcn.pt",weights_only=True));models.gcn.eval()
    test_metrics=eval_gcn(models.gcn,test)
    env=RoutingEnv(models);target=QNetwork();target.load_state_dict(models.q.state_dict());target.eval();opt=torch.optim.Adam(models.q.parameters(),lr=.001)
    replay=deque(maxlen=12000);rng=random.Random(2026);steps=0;ddlogs=[]
    for ep in range(episodes):
        state,_=env.reset(seed=2000+ep);end=False;total=0;losses=[];counts=[0]*4;epsilon=max(.08,1-ep/max(1,episodes*.8))
        while not end:
            action=rng.randrange(4) if rng.random()<epsilon else models.choose(state);counts[action]+=1
            nxt,r,term,trunc,_=env.step(action);end=term or trunc;replay.append((state,action,r,nxt,end));state=nxt;total+=r;steps+=1
            if len(replay)>=64:
                a,b,c,d,e=zip(*rng.sample(replay,64));x=torch.tensor(np.array(a));act=torch.tensor(b);reward=torch.tensor(c,dtype=torch.float32);nextx=torch.tensor(np.array(d));done=torch.tensor(e,dtype=torch.float32)
                # Double DQN: online network chooses next action; target network evaluates it.
                with torch.no_grad():nextact=models.q(nextx).argmax(1);y=reward+.97*(1-done)*target(nextx).gather(1,nextact[:,None]).squeeze(1)
                prediction=models.q(x).gather(1,act[:,None]).squeeze(1);loss=nn.functional.smooth_l1_loss(prediction,y)
                opt.zero_grad();loss.backward();nn.utils.clip_grad_norm_(models.q.parameters(),5);opt.step();losses.append(loss.item())
            if steps%80==0:target.load_state_dict(models.q.state_dict())
        ddlogs.append({"episode":ep+1,"seed":2000+ep,"reward":total,"epsilon":epsilon,"loss":float(np.mean(losses)) if losses else None,"actions":counts,"success_rate":env.sim.metrics()["success_rate"]})
        if (ep+1)%10==0:print("DDQN",ep+1,"reward",round(total,3),flush=True)
    torch.save(models.q.state_dict(),ARTIFACTS/"ddqn.pt")
    report={"architecture":{"gcn":"GCNConv 8→24→16 + sigmoid head","ddqn":"MLP 8→48→48→4; replay + target network"},"dataset":{"train_seed_range":[100,111],"validation_seed_range":[500,503],"test_seed_range":[1000,1003],"train_graphs":len(train_data),"validation_graphs":len(val),"test_graphs":len(test),"horizon_ticks":3},"gcn_epochs":logs,"gcn_test":test_metrics,"ddqn_episodes":ddlogs,"training_seed":2026,"torch_version":torch.__version__}
    save_json(ARTIFACTS/"training.json",report);print("TEST",test_metrics,flush=True)
def benchmark():
    models=Models();rows=[]
    for name in LAYOUTS:
        for seed in range(3000,3008):
            for policy in ["shortest","risk","adaptive","gcn","ddqn"]:
                s=Simulation(preset(name),Config(seed=seed,population=80,mobility=20,max_ticks=110,policy=policy),models)
                start=time.perf_counter();m=s.run();rows.append({"layout":name,**m,"wall_ms":(time.perf_counter()-start)*1000})
        print("Benchmark",name,flush=True)
    summary=[]
    for policy in ["shortest","risk","adaptive","gcn","ddqn"]:
        a=[r for r in rows if r["policy"]==policy];complete=[r["completion_ticks"] for r in a if r["completion_ticks"] is not None]
        summary.append({"policy":policy,"runs":len(a),"fully_completed":len(complete),"success_rate":np.mean([r["success_rate"] for r in a]).item(),"mean_exposure":np.mean([r["mean_exposure"] for r in a]).item(),"mean_wait":np.mean([r["mean_wait"] for r in a]).item(),"mean_completion_ticks":float(np.mean(complete)) if complete else None,"mean_wall_ms":np.mean([r["wall_ms"] for r in a]).item()})
    save_json(ARTIFACTS/"benchmark.json",{"design":{"layouts":LAYOUTS,"seeds":list(range(3000,3008)),"population":80,"mobility":20,"max_ticks":110,"paired":True},"summary":summary,"rows":rows})
    with (ARTIFACTS/"benchmark.csv").open("w",newline="") as f:w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    print(json.dumps(summary,indent=2),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--epochs",type=int,default=12);p.add_argument("--episodes",type=int,default=80);p.add_argument("--benchmark-only",action="store_true");a=p.parse_args()
    if not a.benchmark_only:train(a.epochs,a.episodes)
    benchmark()
