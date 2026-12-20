"""Generate all DriveTrace results and a standalone HTML report."""
import argparse, base64, csv, html, json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from drivetrace import (benchmark, LABELS, UNKNOWN, CHANNELS, TIME, COMMAND, WINDOWS, score)

BASE=Path(__file__).resolve().parent
PRETTY=["Healthy","Weak supply","Enable loss","Bridge loss","Open load","Shaft jam","High drag"]
CHANNEL_LABELS=["Command only","Speed","Speed + current","Add supply voltage","Add driver voltage"]
palette=["#61758b","#c68c3a","#217a75","#385f93","#9c6c89","#a14b4b","#6e8463"]
def writecsv(path, rows):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def percent(v):
    return "—" if v is None else f"{100*v:.1f}%"

def main(out, train_seed, cal_seed, test_seed):
    out.mkdir(parents=True,exist_ok=True)
    train,cal,test,stress,extra,models,metrics=benchmark(train_seed,cal_seed,test_seed)
    writecsv(out/"metrics.csv",metrics)
    feat_rows=[]
    for split,b in [("train",train),("calibration",cal),("held_out",test),("stress",stress),("unknown",extra)]:
        for idx,label in enumerate(b.labels):
            row=dict(split=split,seed=b.seed,run=idx,label=label)
            for chan,values in b.features.items():
                for i,(start,end) in enumerate(WINDOWS):
                    row[f"{chan}_window{i+1}"]=round(float(values[idx,i]),6)
            feat_rows.append(row)
    writecsv(out/"features.csv",feat_rows)
    full=models["all_measurements"]
    pred_rows=[]; unknown_rows=[]
    for split,b in [("held_out",test),("stress",stress),("unknown",extra)]:
        pred,dist,margin=full.predict(b)
        for idx,actual in enumerate(b.labels):
            pred_rows.append(dict(split=split,seed=b.seed,run=idx,actual=actual,prediction=pred[idx],distance=round(float(dist[idx]),6),margin=round(float(margin[idx]),6)))
        if split=="unknown":
            for label in UNKNOWN:
                sel=b.labels==label
                counts={x:int(np.sum(pred[sel]==x)) for x in LABELS+("uncertain",)}
                unknown_rows.append(dict(fault=label,total=int(sel.sum()),**counts))
    writecsv(out/"predictions.csv",pred_rows);writecsv(out/"unknown_breakdown.csv",unknown_rows)
    # Full model settings are included for reproducibility, not as physical constants.
    (out/"classifier.json").write_text(json.dumps({"channels":full.channels,"feature_mean":full.mean.tolist(),
        "feature_scale":full.scale.tolist(),"centroids":full.centers.tolist(),"distance_limits":full.limit.tolist(),
        "margin_limit":full.margin_limit,"labels":LABELS},indent=2))
    pred,_,_=full.predict(test)
    conf=np.array([[np.sum((test.labels==a)&(pred==b)) for b in LABELS+("uncertain",)] for a in LABELS])
    writecsv(out/"confusion.csv",[dict(actual=a,**{b:int(v) for b,v in zip(LABELS+("uncertain",),row)}) for a,row in zip(LABELS,conf)])
    traces=[]
    examples={}
    for label in LABELS:
        idx=np.flatnonzero(test.labels==label)[0]; trace=test.traces
        examples[label]={k:trace[k][:,idx] for k in trace}
        for i in range(len(TIME)):
            traces.append(dict(scenario=label,time_s=round(float(TIME[i]),3),command=float(COMMAND[i]),**{k:round(float(v[i,idx]),5) for k,v in trace.items()}))
    writecsv(out/"example_traces.csv",traces)
    # Plot results with consistent color and scales.
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":10,"axes.spines.top":False,"axes.spines.right":False,
                         "axes.labelcolor":"#24394b","xtick.color":"#506374","ytick.color":"#506374","axes.edgecolor":"#bdcad3"})
    def metric(name,split="held_out",mode="reject"):
        return next(r for r in metrics if r["method"]==name and r["split"]==split and r["mode"]==mode)
    fig, ax=plt.subplots(figsize=(10,4.7),layout="constrained")
    y=np.arange(len(CHANNELS))
    for offset,split,color,label in [(-.17,"held_out","#217a75","Held-out"),(.17,"stress","#8aa0b5","Stress test")]:
        val=[100*metric(n,split)["known_accuracy"] for n in CHANNELS]
        ax.barh(y+offset,val,height=.30,color=color,label=label)
        for a,b in zip(y+offset,val):ax.text(b+1,a,f"{b:.1f}%",va="center",fontsize=9,color="#24394b")
    ax.set_yticks(y,CHANNEL_LABELS);ax.invert_yaxis();ax.set_xlim(0,100);ax.set_xlabel("Correct diagnosis / all known test cases (%, abstentions count as non-correct)")
    ax.set_title("Diagnostic value of adding measurements",loc="left",fontweight="bold",pad=14)
    ax.legend(loc="lower right",frameon=False);ax.grid(axis="x",alpha=.18);ax.set_axisbelow(True)
    fig.savefig(out/"measurement_ablation.png",dpi=140,facecolor="white");plt.close(fig)
    fig,ax=plt.subplots(figsize=(9.3,6),layout="constrained")
    im=ax.imshow(conf,cmap="Blues",vmin=0,vmax=120,aspect="auto")
    for i in range(conf.shape[0]):
        for j in range(conf.shape[1]):
            ax.text(j,i,str(conf[i,j]),ha="center",va="center",color="white" if conf[i,j]>65 else "#20384d",fontweight="medium")
    ax.set_xticks(range(8),PRETTY+["Uncertain"],rotation=35,ha="right");ax.set_yticks(range(7),PRETTY)
    ax.set_xlabel("Predicted diagnosis");ax.set_ylabel("Injected class")
    ax.set_title("Held-out confusion matrix · all measurements",loc="left",fontweight="bold",pad=12)
    fig.colorbar(im,ax=ax,label="Cases",shrink=.8);fig.savefig(out/"confusion.png",dpi=140,facecolor="white");plt.close(fig)
    # Compare representative traces, using a common command and axis scales.
    fig,axes=plt.subplots(5,1,sharex=True,figsize=(10,8.8),height_ratios=(.7,1,1,1,1),layout="constrained")
    axes[0].plot(TIME,COMMAND,color="#253b4d",lw=1.7);axes[0].set_ylabel("Command")
    axes[0].set_title("Identical commands, different motor outcomes",loc="left",fontweight="bold")
    for ax,chan,unit in zip(axes[1:],["bus","output","current","rpm"],["Supply (V)","Driver (V)","Current (A)","Speed (rpm)"]):
        for label,col in zip(LABELS,palette): 
            # Moving average is for display only, classifier uses recorded windows.
            data=examples[label][chan];ax.plot(TIME[::5],data[::5],lw=1.15,color=col,label=PRETTY[LABELS.index(label)],alpha=.90)
        ax.set_ylabel(unit);ax.grid(alpha=.18)
        for a,b in WINDOWS:ax.axvspan(a,b,color="#98b9b6",alpha=.12,linewidth=0)
    axes[-1].set_xlabel("Virtual time (s)")
    axes[1].legend(ncol=4,fontsize=8,loc="upper center",bbox_to_anchor=(.5,-.06),frameon=False)
    fig.savefig(out/"signal_traces.png",dpi=110,facecolor="white");plt.close(fig)

    mainres=metric("all_measurements"); stressed=metric("all_measurements","stress"); unknown=metric("all_measurements","unknown")
    forced=metric("all_measurements","held_out","forced")
    def img(path):return "data:image/png;base64,"+base64.b64encode((out/path).read_bytes()).decode()
    table=""
    for name,label in zip(CHANNELS,CHANNEL_LABELS):
        a=metric(name);s=metric(name,"stress");u=metric(name,"unknown")
        table+=f"<tr><th scope='row'>{label}</th><td>{percent(a['known_accuracy'])}</td><td>{percent(a['known_coverage'])}</td><td>{percent(a['accepted_accuracy'])}</td><td>{percent(s['known_accuracy'])}</td><td>{percent(u['unknown_rejection'])}</td></tr>"
    utable=""
    for row in unknown_rows:
        utable+=f"<tr><th scope='row'>{html.escape(row['fault'].replace('_',' '))}</th><td>{row['total']}</td><td>{row['uncertain']}</td><td>{100*row['uncertain']/row['total']:.1f}%</td></tr>"
    # Interactive example browser (safe, offline, precomputed data only).
    graph_data={}
    for label,example in examples.items():
        graph_data[label]={k:[round(float(v),3) for v in values[::10]] for k,values in example.items()}
    serialized=json.dumps(graph_data,separators=(",",":"))
    option_html="".join(f"<option value='{k}'>{v}</option>" for k,v in zip(LABELS,PRETTY))
    report=f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>DriveTrace | Motor fault observability</title><style>
:root{{--ink:#1d3142;--muted:#566a79;--line:#d3dfe4;--accent:#19746e;--soft:#eaf4f2;--paper:#f5f7f8}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--paper);color:var(--ink);font:15px/1.65 system-ui,sans-serif}}main{{background:#fff;max-width:1120px;margin:0 auto;padding:clamp(20px,5vw,60px)}}header{{border-top:5px solid var(--accent);padding:28px 0 22px;border-bottom:1px solid var(--line)}}h1{{font-size:clamp(38px,6vw,66px);letter-spacing:-.04em;line-height:1.02;margin:0}}h2{{font-size:24px;margin-top:40px;line-height:1.25;letter-spacing:-.015em}}h3{{margin-bottom:6px}}p{{max-width:84ch}}.intro{{font-size:19px;color:var(--muted);max-width:65ch}}small,.muted{{color:var(--muted)}}.metrics{{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px;margin:24px 0}}.stat{{padding:16px;border:1px solid var(--line);border-radius:8px}}.stat strong{{display:block;font-size:29px;color:var(--accent);font-variant-numeric:tabular-nums;line-height:1.5}}figure{{border:1px solid var(--line);border-radius:8px;overflow:hidden;margin:16px 0}}figure img{{display:block;width:100%}}figcaption{{font-size:13px;color:var(--muted);padding:9px 15px}}.scroll{{overflow:auto}}table{{border-collapse:collapse;min-width:650px;width:100%;font-variant-numeric:tabular-nums;font-size:14px}}th,td{{padding:10px;border-bottom:1px solid var(--line);text-align:right}}th:first-child{{text-align:left}}thead{{background:var(--soft)}}.note{{border-left:4px solid #bd8844;background:#faf5ec;padding:14px 16px}}.diagram{{display:flex;align-items:center;gap:5px;flex-wrap:wrap;margin:20px 0}}.diagram span{{border:1px solid var(--line);padding:12px 14px;border-radius:6px;font-weight:600}}.diagram b{{color:var(--accent)}}.controls{{display:flex;flex-wrap:wrap;gap:12px;align-items:center;padding:13px 16px;background:var(--soft);border-radius:6px}}select{{font:inherit;padding:7px 10px;color:var(--ink);background:#fff;border:1px solid var(--line);border-radius:4px}}#interactive{{display:block;width:100%;height:auto;min-height:160px}}code{{background:#edf2f4;padding:2px 5px;border-radius:4px}}a{{color:#166e67}}footer{{margin-top:28px;padding-top:20px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}}@media print{{body{{background:white}}main{{padding:12px}}figure,.metrics,table{{break-inside:avoid}}}}
</style></head><body><main><header><small>COMPUTATIONAL ENGINEERING · EMBEDDED DRIVE SYSTEMS · SIMULATION ONLY</small><h1>DriveTrace</h1><p class="intro">When a microcontroller says a motor is on, what evidence is needed to know why the shaft is not turning?</p><p>Four-in-One Robotics Car follow-up · brushed DC motor model · 7 modeled classes · 3 unseen faults</p></header>
<div class="metrics"><div class="stat"><small>Held-out correct diagnosis</small><strong>{percent(mainres['known_accuracy'])}</strong>All known cases</div><div class="stat"><small>Accepted predictions</small><strong>{percent(mainres['known_coverage'])}</strong>Coverage</div><div class="stat"><small>Accepted-only accuracy</small><strong>{percent(mainres['accepted_accuracy'])}</strong>Not all cases</div><div class="stat"><small>Unseen-fault rejection</small><strong>{percent(unknown['unknown_rejection'])}</strong>300 compound/unseen cases</div></div>
<h2>Motivation: the robot that would not move</h2><p>During a school robotics-car build, the chassis had been assembled, wires were soldered to the motors and the Arduino uploaded code successfully. The serial output reported motor commands and ultrasonic obstacle detection, and the L298N indicator illuminated; yet neither of the tested driver channels produced motor movement. The project log records roughly 25 days in an earlier attempt and a later troubleshooting phase of approximately 15 days. A motor-only sketch also failed. Neither loaded supply voltage nor the driver's motor output was measured.</p><p>The experience raises an important question: how can we tell whether a failure is upstream of the motor, within the driver, in the circuit, or mechanical? DriveTrace turns that question into a virtual diagnostic experiment. The recorded hardware failure is unresolved; this report cannot identify its cause.</p>
<h2>Signal path and model</h2><div class="diagram"><span>Controller command</span><b>→</b><span>Supply + bridge</span><b>→</b><span>Armature current</span><b>→</b><span>Shaft motion</span></div><p>The model integrates a brushed motor's electrical and mechanical equations: <code>L di/dt = v − R i − Kω</code> and <code>J dω/dt = Ki − Bω − τload</code>. A simplified bridge voltage loss and source internal resistance are included. Its parameters are illustrative ranges, not datasheet measurements of the user's actual device. The model represents one direction of travel and omits switching transients, regeneration, temperature effects and detailed gearbox dynamics.</p>
<h2>Experiment protocol</h2><p>Each trace uses the same 2.4-second virtual command waveform. Seven classes are generated using varied parameters: healthy, weak supply, loss of enable, excess driver loss, open load, locked shaft, and high mechanical drag. Three predefined observation windows summarize four instrument channels. A standardized nearest-centroid classifier learns on 700 simulations; 490 separate known examples calibrate an abstention rule. The held-out test and stressed test each contain 840 cases; 300 examples contain faults not represented in the training classes. Train, calibration and evaluation seeds are distinct. The stress set uses three times the measurement-noise amplitude and additional parameter shifts.</p>
<h2>Measurement ablation</h2><figure><img src="{img('measurement_ablation.png')}" alt="Diagnostic accuracy increases across instrument groups"><figcaption>Known-case accuracy includes abstentions as non-correct diagnoses. The command-only policy abstains on every case because the controller command is identical across classes.</figcaption></figure>
<div class="scroll"><table><thead><tr><th>Measurements</th><th>Test correct</th><th>Coverage</th><th>Accepted accuracy</th><th>Stress correct</th><th>Unknown rejected</th></tr></thead><tbody>{table}</tbody></table></div>
<p>With all channels, the held-out correct diagnosis rate is {percent(mainres['known_accuracy'])}, compared with {percent(metric('speed')['known_accuracy'])} using speed alone. Under stress it falls to {percent(stressed['known_accuracy'])}. Forcing classification instead of abstaining produces {percent(forced['known_accuracy'])} correct on known cases, but it provides no rejection of unfamiliar faults.</p>
<h2>Which faults are still confused?</h2><figure><img src="{img('confusion.png')}" alt="Confusion matrix with seven true classes, seven predicted classes and uncertain"><figcaption>120 held-out cases per known class. Uncertain predictions are displayed instead of hidden or treated as correct.</figcaption></figure>
<h2>Explore the virtual sensor traces</h2><p>Choose a modeled condition and view its simulated driver outputs. The shaded areas in the static plot show the feature windows.</p><div class="controls"><label for="scenario">Example case</label><select id="scenario">{option_html}</select><label for="channel">Measurement</label><select id="channel"><option value="rpm">Shaft speed (rpm)</option><option value="current">Armature current (A)</option><option value="bus">Supply voltage (V)</option><option value="output">Driver voltage (V)</option></select></div><svg id="interactive" viewBox="0 0 750 240" role="img" aria-label="Interactive example data plot"></svg>
<figure><img src="{img('signal_traces.png')}" alt="Same command waveform, different simulated supply voltage, driver voltage, current and rpm for different faults"><figcaption>One representative held-out simulation per class. These are synthetic model outputs; not historic motor measurements.</figcaption></figure>
<h2>Unseen faults and honest uncertainty</h2><div class="scroll"><table><thead><tr><th>Unseen class</th><th>Cases</th><th>Rejected</th><th>Rejection</th></tr></thead><tbody>{utable}</tbody></table></div>
<p>The unknown-fault rejection rate is only {percent(unknown['unknown_rejection'])}. A confident classification can still be wrong when multiple problems overlap or when a fault lies close to a known class. In particular, two physical faults can be observationally equivalent under the chosen channels. More measurements are not a guarantee of unique attribution.</p>
<div class="note"><strong>What the old prototype establishes:</strong> commands were reported, the driver indicator lit, and the motor did not rotate. It does not establish a defective motor, defective driver or insufficient battery power. The classifier cannot retrospectively diagnose that hardware because measurements are absent. No voltage/current values are claimed from the original attempt.</div>
<h2>Reproduce and extend</h2><p>Run <code>python -m unittest discover -s tests -v</code> and <code>python run_experiment.py</code>. The package contains complete model code, feature tables, predictions, confusion counts, model settings, example traces and a follow-up roadmap. To assess generalization, change all three seeds and compare the new held-out and stress results.</p>
<h2>Technical background</h2><ul><li><a href="https://ctms.engin.umich.edu/CTMS/index.php?example=MotorSpeed&section=SystemModeling">University of Michigan CTMS: DC Motor Speed System Modeling</a></li><li><a href="https://www.st.com/en/motor-drivers/l298.html">STMicroelectronics: L298 dual full-bridge driver</a></li><li><a href="https://www.st.com/resource/en/datasheet/cd00000240.pdf">STMicroelectronics: L298 datasheet</a></li></ul>
<footer>Initial simulator, classifier, and benchmark developed with AI assistance. Motivation attributed to the documented robotics-car troubleshooting experience. All model results are synthetic and educational; no hardware diagnosis or qualification is claimed.</footer></main>
<script>
const traceData={serialized};
const svg=document.getElementById('interactive'),scenario=document.getElementById('scenario'),channel=document.getElementById('channel');
const make=(tag,attrs)=>{{const z=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))z.setAttribute(k,v);svg.appendChild(z);return z}};
function draw(){{svg.replaceChildren();const values=traceData[scenario.value][channel.value];const all=Object.values(traceData).flatMap(x=>x[channel.value]);const min=Math.min(0,...all);const max=Math.max(...all);const span=Math.max(max-min,.0001);let X=i=>62+(i/(values.length-1))*666,Y=v=>190-((v-min)/span)*154;
for(let i=0;i<5;i++){{const v=min+(span*i/4);make('line',{{x1:62,x2:728,y1:Y(v),y2:Y(v),stroke:'#d5e0e7'}});const q=make('text',{{x:53,y:Y(v)+4,'text-anchor':'end',fill:'#576a79','font-size':11}});q.textContent=v.toFixed(channel.value==='rpm'?0:2)}}
make('polyline',{{points:values.map((v,i)=>X(i)+','+Y(v)).join(' '),stroke:'#19746e','stroke-width':2.3,fill:'none','stroke-linejoin':'round'}});for(let i=0;i<=4;i++){{const t=make('text',{{x:62+(666*i/4),y:210,'text-anchor':'middle',fill:'#576a79','font-size':11}});t.textContent=(2.38*i/4).toFixed(2)}}const label=make('text',{{x:395,y:230,'text-anchor':'middle',fill:'#576a79','font-size':12}});label.textContent='Virtual time (s)';}}
scenario.addEventListener('change',draw);channel.addEventListener('change',draw);draw();
</script></body></html>"""
    (out/"DriveTrace_Report.html").write_text(report,encoding="utf-8")
    print(json.dumps({"held_out":mainres,"stress":stressed,"unknown":unknown,"speed":metric("speed"),"forced":forced,
        "total_simulations":sum(len(x.labels) for x in (train,cal,test,stress,extra))},indent=2))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,default=BASE/"results");p.add_argument("--train-seed",type=int,default=10);p.add_argument("--cal-seed",type=int,default=20);p.add_argument("--test-seed",type=int,default=30)
    a=p.parse_args();main(a.output,a.train_seed,a.cal_seed,a.test_seed)
