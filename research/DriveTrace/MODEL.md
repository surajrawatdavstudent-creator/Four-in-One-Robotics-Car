# Model and evaluation notes

## Electrical and mechanical abstraction

For a brushed DC motor with armature resistance R, inductance L, back-emf and torque constant K (SI), rotor inertia J, viscous drag B, and opposing load torque T:

```text
L di/dt = v - R i - K*w
J dw/dt = K*i - B*w - T
```

The virtual command d (0, 0.45, 0.85, then 0) is common to all cases. The bridge model uses source open-circuit voltage Voc, source resistance Rb, bridge offset Vdrop and bridge resistance Rd.

```text
R_eff = R + d*(Rb + Rd)
V_ideal = d*max(Voc - Vdrop, 0)
I_target = (V_ideal - K*w)/R_eff
I_next = max(0, I_target + (I - I_target)*exp(-R_eff*dt/L))
w_next = max(0, w + dt*(K*I_next - B*w - T)/J)
V_bus = Voc - Rb*d*I_next
V_driver = d*max(0, V_bus - Vdrop - Rd*I_next)
```

The current update is exact for fixed angular speed and command over a step; speed uses an Euler step. Nonnegative constraints represent a simplified motoring-only regime, not a physical H-bridge switching model. Shaft speed is motor-side speed; no gear ratio is assumed.

### Default illustrative parameter ranges

| Variable | Range |
| --- | --- |
| Armature resistance | 3.8–7.0 Ω |
| Armature inductance | 3–9 mH |
| K | 0.018–0.029 N·m/A (also V·s/rad in SI) |
| Inertia | 1.2–3.4 × 10⁻⁵ kg·m² |
| Viscous drag | 3.5–8.0 × 10⁻⁵ N·m·s/rad |
| Opposing load | 0.0035–0.0075 N·m |
| Open-circuit supply | 5.7–6.6 V |
| Source resistance | 0.20–0.60 Ω |
| Driver offset | 1.15–1.90 V |
| Driver resistance | 0.35–0.75 Ω |
| Sampling step | 2 ms |

These values are hypotheses for the educational simulator. They should not be used as specifications for the original hardware or as a wiring/power recommendation. The ST L298 datasheet establishes bridge behavior and voltage-loss context; exact losses depend on the real device and conditions.

### Fault injection

- Weak supply: lower open-circuit voltage and higher source resistance.
- Enable loss: effective command becomes zero, although the requested command is unchanged.
- Bridge loss: higher driver offset and effective resistance.
- Open load: armature current is zero; driver terminal voltage may still exist.
- Shaft jam: shaft speed is constrained to zero despite current.
- High drag: increased viscous drag and opposing torque.
- Unknown classes: simultaneous supply/drag, simultaneous open/enable, or increased armature resistance.

Each trace has noisy channels for speed, current, supply voltage and driver-side output. Negative near-zero measurement samples reflect noise, not negative physical speed/current.

## Features and classifier

For each channel, compute arithmetic means in three fixed windows: [0.65, 0.84), [1.00, 1.18), and [1.55, 1.84) seconds. Standardization uses training means and standard deviations. For each trained class, calculate its feature-space centroid. The nearest standardized centroid minimizes the root mean squared feature distance. No truth labels are used during prediction.

The calibration data sets each class's maximum tolerated distance to its 98th percentile true-class distance. An ambiguity threshold uses the 5th percentile difference between nearest and second-nearest distances on correctly classified calibration examples. Prediction abstains when either distance or ambiguity is unacceptable. These are heuristic thresholds, not calibrated posterior probabilities.

## Dataset protocol

| Split | Count | Seed (default) |
| --- | ---: | ---: |
| Train, 100/class | 700 | 10 |
| Calibration, 70/class | 490 | 20 |
| Held-out test, 120/class | 840 | 30 |
| Stress test, 120/class | 840 | 1030 |
| Unseen faults, 100/class | 300 | 2030 |

Stress data adds three times the measurement noise amplitude, plus shifted motor and supply parameters. All splits use separate random seeds. Labels are balanced by construction, not representative of field-fault frequencies. The same generated test cases are compared across measurement configurations (paired evaluation). Results depend on the specified ranges and classifier, not on universally valid failure signatures.

## Output dictionary

- `features.csv`: one row per synthetic run, split, seed, run ID, injected label, and mean channel values per observation window. Speed = rpm; current = A; bus/output = V.
- `predictions.csv`: full-measurement model predictions, nearest distance and margin on held-out, stress, and unknown splits.
- `metrics.csv`: all comparison methods and rejection/forced modes; accuracy counts abstentions as not correct; coverage is fraction not abstained; accepted accuracy excludes abstentions. Unknown rejection is the fraction of unseen cases marked uncertain.
- `confusion.csv`: held-out counts with an explicit uncertain column.
- `unknown_breakdown.csv`: predicted labels and abstentions for each unseen condition.
- `classifier.json`: array order, fitted scaler, class centroids, limits and ambiguity threshold.
- `example_traces.csv`: one held-out trace per known class (virtual time, requested command, noisy channels).
- Report and figures: generated by the same script; CSV feature and trace samples are rounded for readability.

## What this cannot establish

Even the full instrumentation set can confound mechanically similar faults, and the virtual simulator cannot infer outcomes for the builder's original device. Without actual observed measurements, the prior hardware cause is unidentified.
