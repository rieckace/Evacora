import numpy as np
import pytest
from evacora.engine import Simulation,preset,Config,Layout
from evacora.models import Models
from evacora.train import RoutingEnv
@pytest.fixture(scope="module")
def models():return Models()
def simple():
    return Layout(name="test",width=5,height=5,cells=["accessible-exit"]+["floor"]*24)
def test_graph_orthogonality():
    s=Simulation(preset(),Config(policy="shortest"));w=s.layout.width
    for u,v in s.graph.edges:
        assert abs(u%w-v%w)+abs(u//w-v//w)==1 and s.cells[u]!="wall" and s.cells[v]!="wall"
def test_known_distance():
    s=Simulation(simple(),Config(policy="shortest"));d,n=s.field("shortest",False);assert d[24]==8 and n[0]==-1
def test_restricted_mask():
    l=simple();l.cells[1]="stairs";l.cells[0]="exit";l.cells[24]="accessible-exit";s=Simulation(l,Config(policy="shortest"))
    d,_=s.field("shortest",True);assert np.isinf(d[1]) and np.isinf(d[0]) and d[24]==0
def test_closure():
    s=Simulation(preset(),Config(policy="adaptive"));s.tick=25;s.update_environment();assert s.blocked[s.layout.closures[0].cell]
def test_pair_seed():
    a=Simulation(preset(),Config(policy="shortest"));b=Simulation(preset(),Config(policy="gcn"))
    assert [(x.cell,x.restricted) for x in a.agents]==[(x.cell,x.restricted) for x in b.agents]
@pytest.mark.parametrize("policy",["shortest","risk","adaptive","gcn","ddqn"])
def test_conservation(policy,models):
    s=Simulation(preset(),Config(policy=policy,max_ticks=45,population=45,mobility=40),models)
    while not s.done:
        before=[a.cell for a in s.agents];s.step()
        assert s.occupancy.sum()+s.evacuated==45
        for i,a in enumerate(s.agents):
            if a.exit_tick is None and a.cell!=before[i]:
                assert not s.blocked[a.cell] and s.cells[a.cell]!="wall"
                if a.restricted:assert s.restricted_mask[a.cell]
    assert s.metrics()["evacuated"]==s.history[-1]["evacuated"]
def test_gcn_checkpoint(models):
    s=Simulation(preset(),Config(),models);predict=models.predict(s);assert predict.shape==(s.n,) and np.isfinite(predict).all() and (predict>=0).all() and (predict<=1).all() and not predict[~s.walk].any()
    assert np.std(predict[s.walk])>0
def test_ddqn_checkpoint(models):
    s=Simulation(preset(),Config(),models);s.predict();assert 0<=models.choose(s.state())<4
def test_gymnasium(models):
    env=RoutingEnv(models);o,_=env.reset(seed=123);assert env.observation_space.contains(o);o,r,term,trunc,_=env.step(3);assert env.observation_space.contains(o) and isinstance(r,float) and not (term and trunc)
def test_no_completion_unreachable():
    l=simple();l.cells[1]=l.cells[5]="wall";s=Simulation(l,Config(policy="shortest",population=5,max_ticks=10));m=s.run();assert m["evacuated"]==0 and m["completion_ticks"] is None
def test_no_hazard():
    s=Simulation(simple(),Config(policy="adaptive",population=5,max_ticks=30));assert s.run()["mean_exposure"]==0
def test_determinism(models):
    a=Simulation(preset(),Config(policy="ddqn",population=30,max_ticks=40),models);b=Simulation(preset(),Config(policy="ddqn",population=30,max_ticks=40),models);a.run();b.run();assert a.history==b.history and a.actions==b.actions
