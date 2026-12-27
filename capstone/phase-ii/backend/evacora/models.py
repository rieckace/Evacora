"""Supervised graph occupancy forecast and Double DQN policy selector."""
from pathlib import Path
import os, hashlib
import numpy as np
import torch
from torch import nn
from torch_geometric.nn import GCNConv
torch.set_num_threads(int(os.environ.get("EVACORA_TORCH_THREADS","1")))
ARTIFACTS=Path(__file__).resolve().parents[2]/"research"
class CongestionGCN(nn.Module):
    def __init__(self):
        super().__init__();self.conv1=GCNConv(8,24);self.conv2=GCNConv(24,16);self.head=nn.Linear(16,1)
    def forward(self,x,edge):
        x=self.conv1(x,edge).relu();x=self.conv2(x,edge).relu()
        return self.head(x).squeeze(-1).sigmoid()
class QNetwork(nn.Module):
    def __init__(self):
        super().__init__();self.layers=nn.Sequential(nn.Linear(8,48),nn.ReLU(),nn.Linear(48,48),nn.ReLU(),nn.Linear(48,4))
    def forward(self,x):return self.layers(x)
class Models:
    def __init__(self,directory=ARTIFACTS,load=True):
        self.gcn=CongestionGCN();self.q=QNetwork()
        if load:
            self.gcn.load_state_dict(torch.load(Path(directory)/"gcn.pt",map_location="cpu",weights_only=True))
            self.q.load_state_dict(torch.load(Path(directory)/"ddqn.pt",map_location="cpu",weights_only=True))
        self.provenance={name:hashlib.sha256((Path(directory)/name).read_bytes()).hexdigest() for name in ("gcn.pt","ddqn.pt")} if load else {}
        self.gcn.eval();self.q.eval()
    @torch.inference_mode()
    def predict(self,sim):
        x=torch.from_numpy(sim.features());e=torch.from_numpy(sim.edge_index)
        pred=self.gcn(x,e).numpy();return (pred*sim.walk).astype(np.float32)
    @torch.inference_mode()
    def choose(self,state):return int(self.q(torch.from_numpy(state)).argmax().item())
