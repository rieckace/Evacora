"""Paired descriptive effect estimates from actual benchmark rows."""
import json
import numpy as np
from .models import ARTIFACTS
def analyze():
    data=json.loads((ARTIFACTS/"benchmark.json").read_text());rows=data["rows"];indexed={(r["layout"],r["seed"],r["policy"]):r for r in rows};pairs=sorted({(r["layout"],r["seed"]) for r in rows});rng=np.random.default_rng(2026)
    effects=[]
    for treatment in ["risk","adaptive","gcn","ddqn"]:
        for baseline in (["shortest","adaptive"] if treatment in ("gcn","ddqn") else ["shortest"]):
            for metric in ["success_rate","mean_exposure","mean_wait"]:
                diff=np.array([indexed[(l,s,treatment)][metric]-indexed[(l,s,baseline)][metric] for l,s in pairs])
                boot=diff[rng.integers(0,len(diff),size=(3000,len(diff)))].mean(1)
                effects.append({"policy":treatment,"baseline":baseline,"metric":metric,"mean_paired_difference":float(diff.mean()),"descriptive_bootstrap_interval_95":[float(x) for x in np.quantile(boot,[.025,.975])],"pairs":len(diff)})
    out={"warning":"Intervals summarize resampled layout-seed pairs only; shared layout families and synthetic data limit generalization. No hypothesis significance claim.","effects":effects}
    (ARTIFACTS/"paired-effects.json").write_text(json.dumps(out,indent=2));return out
if __name__=="__main__":analyze()
