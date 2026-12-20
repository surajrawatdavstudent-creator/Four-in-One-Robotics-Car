"""Educational averaged DC-drive simulation and measurement-ablation classifier.

All parameters are illustrative, not measurements of the builder's motor or L298N.
This file models a virtual experiment only; it does not operate hardware.
"""
from dataclasses import dataclass
import numpy as np

DT = 0.002
TIME = np.arange(0, 2.4, DT)
COMMAND = np.select([TIME < .25, TIME < .85, TIME < 1.85], [0., .45, .85], default=0.)
LABELS = ("healthy", "weak_supply", "enable_loss", "bridge_loss", "open_load", "shaft_jam", "high_drag")
UNKNOWN = ("supply_and_drag", "open_and_enable", "high_armature_R")
ALL_LABELS = LABELS + UNKNOWN
CHANNELS = {
    "command_only": (),
    "speed": ("rpm",),
    "speed_current": ("rpm","current"),
    "plus_supply": ("rpm","current","bus"),
    "all_measurements": ("rpm","current","bus","output"),
}
WINDOWS = ((.65,.84),(1.00,1.18),(1.55,1.84))

@dataclass
class Batch:
    labels: np.ndarray
    seed: int
    features: dict
    traces: dict | None = None

def simulate(labels, seed, *, noise=1., stress=False, record=False):
    """One or more simulated drives with shared command, varied parameters.

    Model has motor-side angular velocity, no gearing conversion. Motor current
    is the averaged positive motoring current; no regeneration/freewheel model.
    The output channel is mean voltage at the driver-side terminals, not proof
    of voltage across a disconnected motor. All readings are independently noisy.
    """
    labels=np.asarray(labels)
    if not len(labels) or not set(labels).issubset(ALL_LABELS):
        raise ValueError("unknown or empty fault label list")
    rng=np.random.default_rng(seed); n=len(labels)
    R=rng.uniform(3.8,7.0,n); L=rng.uniform(.003,.009,n)
    K=rng.uniform(.018,.029,n); J=rng.uniform(1.2e-5,3.4e-5,n)
    B=rng.uniform(3.5e-5,8.0e-5,n); load=rng.uniform(.0035,.0075,n)
    voc=rng.uniform(5.7,6.6,n); rb=rng.uniform(.20,.60,n)
    vdrop=rng.uniform(1.15,1.9,n); rd=rng.uniform(.35,.75,n)
    weak=np.isin(labels,["weak_supply","supply_and_drag"]); voc[weak]=rng.uniform(3.2,4.9,n)[weak]; rb[weak]=rng.uniform(1.3,3.5,n)[weak]
    bridge=labels=="bridge_loss"; vdrop[bridge]=rng.uniform(3.15,4.65,n)[bridge]; rd[bridge]=rng.uniform(.9,1.7,n)[bridge]
    drag=np.isin(labels,["high_drag","supply_and_drag"]); B[drag]*=rng.uniform(4,8,n)[drag]; load[drag]+=rng.uniform(.008,.024,n)[drag]
    highr=labels=="high_armature_R"; R[highr]*=rng.uniform(2.5,5.5,n)[highr]
    disabled=np.isin(labels,["enable_loss","open_and_enable"])
    open_load=np.isin(labels,["open_load","open_and_enable"]); jam=labels=="shaft_jam"
    if stress:
        R*=rng.uniform(.75,1.35,n); J*=rng.uniform(.70,1.5,n)
        voc+=rng.normal(0,.18,n); B*=rng.uniform(.75,1.4,n)
    current=np.zeros(n); w=np.zeros(n)
    samples={k:np.zeros((len(TIME),n)) for k in ("rpm","current","bus","output")}
    for i,d in enumerate(COMMAND):
        duty=d*(~disabled)
        # Integrate current analytically assuming angular speed constant over DT.
        effective_R=R+duty*(rb+rd)
        ideal=duty*np.maximum(voc-vdrop,0)
        target=(ideal-K*w)/effective_R
        current=np.maximum(0,target+(current-target)*np.exp(-effective_R*DT/L))
        current[open_load]=0
        # Unidirectional load model includes Coulomb-like opposing torque.
        accel=(K*current-load-B*w)/J
        w=np.maximum(0,w+DT*accel); w[jam]=0
        bus=voc-rb*duty*current
        output=duty*np.maximum(0,bus-vdrop-rd*current)
        samples["rpm"][i]=w*60/(2*np.pi)+rng.normal(0,28*noise,n)
        samples["current"][i]=current+rng.normal(0,.025*noise,n)
        samples["bus"][i]=bus+rng.normal(0,.045*noise,n)
        samples["output"][i]=output+rng.normal(0,.06*noise,n)
    feats={}
    for name,values in samples.items():
        feats[name]=np.column_stack([values[(TIME>=a)&(TIME<b)].mean(axis=0) for a,b in WINDOWS])
    return Batch(labels,seed,feats,samples if record else None)

def matrix(batch, channels):
    if not channels: return np.zeros((len(batch.labels),1))
    return np.concatenate([batch.features[name] for name in channels],axis=1)

@dataclass
class Model:
    channels: tuple
    mean: np.ndarray
    scale: np.ndarray
    centers: np.ndarray
    limit: np.ndarray
    margin_limit: float

    def distances(self,batch):
        z=(matrix(batch,self.channels)-self.mean)/self.scale
        return np.sqrt(((z[:,None,:]-self.centers[None,:,:])**2).mean(axis=2))

    def predict(self,batch, *, reject=True):
        ds=self.distances(batch); order=np.argsort(ds,axis=1)
        idx=order[:,0]; rows=np.arange(len(idx)); best=ds[rows,idx]
        margin=ds[rows,order[:,1]]-best
        predicted=np.asarray(LABELS,dtype="<U24")[idx]
        if reject:
            ambiguous=(best>self.limit[idx])|(margin<self.margin_limit)
            predicted[ambiguous]="uncertain"
        return predicted,best,margin

def fit(train,cal,channels):
    """Training fits centroids/scales; known-class calibration sets rejection."""
    if not channels: raise ValueError("command-only cannot distinguish any class")
    X=matrix(train,channels); mean=X.mean(axis=0); scale=np.maximum(X.std(axis=0),1e-8)
    z=(X-mean)/scale
    centers=np.array([z[train.labels==c].mean(axis=0) for c in LABELS])
    model=Model(tuple(channels),mean,scale,centers,np.ones(len(LABELS)),0.)
    ds=model.distances(cal)
    # Calibration known classes only, using true-class distance, not test labels.
    limit=np.array([np.quantile(ds[cal.labels==c,i],.98) for i,c in enumerate(LABELS)])
    idx=np.argsort(ds,axis=1); rows=np.arange(len(idx))
    margin=ds[rows,idx[:,1]]-ds[rows,idx[:,0]]
    correct=np.asarray(LABELS)[idx[:,0]]==cal.labels
    model.limit=np.maximum(limit,1e-6)
    model.margin_limit=float(np.quantile(margin[correct],.05)) if correct.any() else 0.
    return model

def score(labels,pred):
    labels=np.asarray(labels); pred=np.asarray(pred); accepted=pred!="uncertain"
    known=np.isin(labels,LABELS); correct=(labels==pred)&known
    return {
        "known_accuracy":float(correct[known].mean()) if known.any() else None,
        "known_coverage":float(accepted[known].mean()) if known.any() else None,
        "accepted_accuracy":float(correct[known&accepted].mean()) if (known&accepted).any() else None,
        "unknown_rejection":float((~accepted[~known]).mean()) if (~known).any() else None,
        "known_count":int(known.sum()),"unknown_count":int((~known).sum()),
    }

def balanced(labels,count):
    return np.repeat(np.array(labels),count)

def benchmark(train_seed=10,cal_seed=20,test_seed=30):
    if len({train_seed,cal_seed,test_seed,test_seed+1000,test_seed+2000})!=5:
        raise ValueError("train, calibration and all three test seeds must be distinct")
    train=simulate(balanced(LABELS,100),train_seed)
    cal=simulate(balanced(LABELS,70),cal_seed)
    test=simulate(balanced(LABELS,120),test_seed,record=True)
    stress=simulate(balanced(LABELS,120),test_seed+1000,noise=3.,stress=True)
    extra=simulate(balanced(UNKNOWN,100),test_seed+2000)
    rows=[]; models={}
    for name,channels in CHANNELS.items():
        if not channels:
            for split,b in [("held_out",test),("stress",stress),("unknown",extra)]:
                rows.append(dict(method=name,split=split,mode="reject",**score(b.labels,np.repeat("uncertain",len(b.labels)))))
            continue
        m=fit(train,cal,channels);models[name]=m
        for split,b in [("held_out",test),("stress",stress),("unknown",extra)]:
            for reject in (False,True):
                pred,_,_=m.predict(b,reject=reject)
                rows.append(dict(method=name,split=split,mode="reject" if reject else "forced",**score(b.labels,pred)))
    return train,cal,test,stress,extra,models,rows
