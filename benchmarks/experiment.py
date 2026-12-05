from dataclasses import replace
from pathlib import Path
from time import perf_counter_ns
from importlib.metadata import version
import numpy as np
from threadpoolctl import threadpool_limits
from eval_lab.contracts import Scenario
from eval_lab.datasets.synthetic import generate
from eval_lab.split import partitions
from eval_lab.train import fit_models, matrix
from eval_lab.calibrate import fit_calibrator

def measure(cfg):
    scenario=replace(Scenario.load(Path("configs/leakage-demo.yaml")),seed=cfg["seed"])
    p=generate(scenario)
    split={s.name:s for s in partitions(p,scenario)}
    s=split["temporal"]
    role=[s.train,s.calibration,s.test,s.audit]
    assert len(set(np.concatenate(role)))==len(p)==sum(map(len,role))
    bounds=[[int(p.day[ids].min()),int(p.label_day[ids].max())] for ids in role]
    assert all(bounds[i][1]<=bounds[i+1][0] for i in range(3))
    group=split["group"];groups=[set(p.unit[k]) for k in (group.train,group.calibration,group.test)]
    assert all(not a&b for i,a in enumerate(groups) for b in groups[i+1:])
    assert all(np.array_equal(v.audit,s.audit) for v in split.values())
    train=[];predict=[]; reference=None
    with threadpool_limits(limits=1):
        for i in range(cfg["warmup"]+cfg["blocks"]):
            t=perf_counter_ns();_,model=fit_models(p,s,scenario.seed)
            cal=model.predict_proba(matrix(p,s.calibration))[:,1]
            sigmoid=fit_calibrator(cal,p.y[s.calibration],p.X[s.calibration,0].astype(int),s.calibration)
            fitted=perf_counter_ns()
            raw=model.predict_proba(matrix(p,s.audit))[:,1]
            adj=sigmoid.predict(raw);end=perf_counter_ns()
            if reference is None:reference=(raw.copy(),adj.copy())
            assert np.array_equal(raw,reference[0]) and np.array_equal(adj,reference[1])
            if i>=cfg["warmup"]:
                train.append((fitted-t)/1e6);predict.append((end-fitted)/1e6)
    y=p.y[s.audit];units=p.unit[s.audit];delta=(adj-y)**2-(raw-y)**2
    unit_ids=np.unique(units)
    sums=np.array([delta[units==u].sum() for u in unit_ids]);counts=np.array([sum(units==u) for u in unit_ids])
    draw=np.random.default_rng(scenario.seed+41).integers(0,len(unit_ids),size=(cfg["bootstrap"],len(unit_ids)))
    intervals=np.quantile(sums[draw].sum(axis=1)/counts[draw].sum(axis=1),[.025,.975]).tolist()
    scores={"raw":float(np.mean((raw-y)**2)),"calibrated":float(np.mean((adj-y)**2))}
    def decisions(scores):
        positive=scores>=cfg["threshold"]
        return {"FP":int(np.sum(positive & (y==0))),"FN":int(np.sum(~positive & (y==1)))}
    ledger=[dict(row=int(r),unit=int(u),day=int(d),target=int(v),raw=float(a),calibrated=float(b)) for r,u,d,v,a,b in zip(s.audit,units,p.day[s.audit],y,raw,adj,strict=True)]
    return {"datasetHash":p.digest,"versions":{"scikit-learn":version("scikit-learn"),"numpy":np.__version__},
            "observations":{"rows":len(p),"roleRows":dict(zip(("train","calibration","test","audit"),map(len,role))),"temporalBounds":bounds,
            "groupIntersections":[len(groups[0]&groups[1]),len(groups[0]&groups[2]),len(groups[1]&groups[2])],
            "audit":ledger,"brier":scores,"pairedDelta":float(delta.mean()),"cluster95":intervals,"clusters":len(unit_ids),"decisions":{"raw":decisions(raw),"calibrated":decisions(adj)}},
            "timings":{"fit_and_calibrate_ms":train,"forward_audit_predict_ms":predict}}
