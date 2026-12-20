# DriveTrace | Motor-fault diagnosis and observation

**A reproducible investigation of why a motor can fail to rotate even when its controller reports a successful command.**

DriveTrace is a computational follow-up to the [Four-in-One Robotics Car](../../README.md), not a claim that the original hardware problem has been fixed. It compares diagnostic information from a virtual brushed DC motor, a simplified L298N-like H-bridge and several simulated electrical and mechanical failure modes.

![Diagnostic accuracy for progressively richer measurements](results/measurement_ablation.png)

## How I got this idea

The original robotics-car prototype was supposed to combine four different modes on one platform: obstacle avoidance, line following, person following and wireless manual driving. Before any of those modes could be integrated, the motor had to move reliably.

I assembled the chassis, learned soldering because several components arrived without attached wires, studied the L298N motor driver's terminals and enable inputs, and tried different firmware and wiring configurations. The development log records an earlier attempt of roughly 25 days and a later troubleshooting phase lasting approximately 15 days. Both driver channels were tested. Despite successful Arduino uploads, serial messages reporting motor operation and obstacle detection, and a lit driver indicator, the motor did not rotate. Even the motor-only sketch failed.

That experience made me interested in the distinction between a controller's command and the physical outcome. A program can execute successfully while the electrical or mechanical system fails. DriveTrace grew from this unresolved question: *what evidence is needed to distinguish the different possible causes of a stationary motor?*

The initial computational model, classifier and report were developed with AI assistance. The project motivation comes from the documented hardware experience. Independent reproduction, modifications and hardware validation are the next steps.

Read the [original test log](../../docs/TEST-LOG.md) and [development log](../../docs/DEVELOPMENT-LOG.md) for the evidence available at the time.

## What was actually investigated

- Seven modeled classes: healthy, weak supply, enable loss, bridge loss, open load, shaft jam, high mechanical drag.
- Three additional unseen conditions: supply plus drag, open plus enable loss, and high armature resistance.
- Five observation configurations, starting with software commands and incrementally adding speed, current, supply voltage and driver output voltage.
- 3,170 synthetic runs across separate training, calibration, held-out tests, stressed tests and unseen-fault tests.
- Eleven automated behavioral tests.
- An abstention mechanism that marks an uncertain diagnosis rather than always predicting a known class.

**[Open the full report](results/DriveTrace_Report.html) (download and open locally for the interactive chart)** · [Metrics](results/metrics.csv) · [Confusion matrix](results/confusion.csv) · [Example traces](results/example_traces.csv)

## What the experiment found

| Available measurements | Held-out correct (all known cases) | Stress-test correct |
| --- | ---: | ---: |
| Command only | 0.0% (all abstained) | 0.0% |
| Speed | 33.0% | 23.5% |
| Speed and current | 51.5% | 39.5% |
| Also supply voltage | 66.3% | 54.4% |
| Also driver voltage | **76.4%** | **68.6%** |

With all measurements, the model accepted 85.2% of the known held-out cases. Among those accepted cases, 89.7% were diagnosed correctly. Only 33.3% of unseen faults were rejected, so uncertainty handling is far from reliable for all unfamiliar failures.

The speed-only classifier was substantially less informative because many different faults lead to the same outcome: little or no observed rotation. The most difficult known distinction in this model was between a locked shaft and high mechanical drag.

![Held-out confusion matrix](results/confusion.png)

These are computed synthetic results under the chosen model and parameter ranges; they are not actual motor failure statistics.

## Reproduce locally

From the DriveTrace directory, using Python 3.10+:

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python run_experiment.py
```

To repeat with new independent seeds:

```sh
python run_experiment.py --train-seed 101 --cal-seed 202 --test-seed 303 --output results_repeat
```

Open `results/DriveTrace_Report.html` in a browser to explore the report and example signals without network access.

## Repository layout

| File | Purpose |
| --- | --- |
| [drivetrace.py](drivetrace.py) | Averaged electrical/mechanical motor model, feature extraction, diagnostic classifier |
| [run_experiment.py](run_experiment.py) | Benchmark, plots, CSVs, offline interactive report |
| [tests](tests/) | Eleven behavioral tests |
| [results](results/) | Measurements (synthetic), predictions, metrics, visualizations and trained model settings |
| [MODEL.md](MODEL.md) | Model equations, parameter assumptions, split strategy and data dictionary |
| [CASE_STUDY.md](CASE_STUDY.md) | Original prototype observations and what remains unverified |
| [NEXT_STEPS.md](NEXT_STEPS.md) | Independent engineering extension |

## Limitations and integrity

This is an educational averaged DC-drive model with simplified driver loss, supply sag and static load. It omits actual PWM switching, thermal behavior, bidirectional current, gearbox compliance, variable brush contact and many hardware fault modes. The range assumptions are illustrative rather than calibrated to the specific motor, battery holder or driver used in the robotics car.

The classifier is evaluated only on synthetic generated data, including stressed and unseen configurations. It may confidently misdiagnose unfamiliar failures. No measurement of the original motor's current, loaded supply voltage or motor-terminal voltage was available. It would be inaccurate to conclude that the motor itself was defective, the driver was faulty or the supply was too weak.

Background references:
- [University of Michigan CTMS — DC Motor Speed: System Modeling](https://ctms.engin.umich.edu/CTMS/index.php?example=MotorSpeed&section=SystemModeling)
- [STMicroelectronics — L298 Dual Full-Bridge Driver](https://www.st.com/en/motor-drivers/l298.html)
- [STMicroelectronics — L298 Datasheet](https://www.st.com/resource/en/datasheet/cd00000240.pdf)

The project inherits the existing robotics-car repository's license.
