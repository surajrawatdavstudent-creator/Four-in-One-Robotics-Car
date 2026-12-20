# Four-in-One Robotics Car

An experimental school-level robotics project to build one car capable of four distinct driving modes instead of four separate single-purpose robots.

**Status: Prototype unsuccessful — active learning project, not a completed robot.** The chassis was assembled and the Arduino and ultrasonic-detection logic worked in bench tests, but reliable motor movement was not achieved. The exact cause remains unresolved. None of the four driving modes is claimed as completed.

## Motivation and original idea

As a school student, I wanted to go beyond common tutorial projects that implement only one feature. My aim was to integrate multiple sensing and control methods on a shared chassis, with a single motor-control system and a mode manager. This was intended as an ambitious, multi-stage learning project rather than a copy of a finished tutorial.

## Planned modes

| Mode | Intended behavior |
| --- | --- |
| Obstacle avoidance | Detect nearby obstacles and make safe movement decisions |
| Line following | Follow a marked path using reflectance sensing |
| Person following | Follow a designated, consenting target person; a reliable way to distinguish that person from others remains a research and design challenge |
| Wireless manual driving | Allow the operator to send movement and stop commands remotely |

Automatic mode selection and a shared stop mechanism are integration goals, not a separate demonstrated driving mode. The target-identification and wireless hardware are future design decisions.

## Prototype outcome — December 2026

I assembled a chassis, learned soldering to connect unpinned components and motor wires, and spent approximately 15 days on this latest troubleshooting phase. I tried several wiring and firmware variations and tested both L298N motor channels. The Arduino IDE reported successful upload; the Serial Monitor reported motor commands and obstacle detection. The driver indicator illuminated, but the motor did not rotate in the integrated circuit. A motor-only sketch also failed to produce movement.

This was an unsuccessful integration attempt, not evidence that any particular part is defective. Motor-supply voltage and driver output under load were not measured; the software messages did not prove actual motor movement.

## What I learned

- Practical soldering and attaching leads to components supplied without headers or wires.
- L298N power terminals, logic supply, input pins, enable pins, jumper caps and output channels.
- How control signals determine a geared motor's direction, enable state and speed.
- Separate motor and logic supplies, common grounding and the importance of adequate power delivery.
- Chassis assembly, subsystem testing, iterative debugging and patience when a system does not behave as expected.
- Honest documentation of a negative result, including what was observed and what remains unknown.

## DriveTrace — computational follow-up

The unresolved drive failure motivated **[DriveTrace](research/DriveTrace/README.md)**, an AI-assisted computational experiment investigating the evidence needed to diagnose a stationary DC motor when its controller is reporting successful commands.

- 3,170 synthetic simulations across seven known classes and three unseen fault conditions.
- Five observation configurations, from command-only to speed, current, supply and driver voltage.
- 76.4% correct diagnoses across all held-out known cases; 89.7% accuracy among the 85.2% of cases where the classifier accepted a diagnosis.
- Eleven automated tests, reproducible data, confusion matrices and an interactive offline report.

[Project and source](research/DriveTrace/README.md) · [Original failure case study](research/DriveTrace/CASE_STUDY.md) · [Report and plots](research/DriveTrace/results/)

**Important:** This is a simulated investigation, not a repair or diagnosis of the original motor. The integrated car remains unsuccessful and the actual hardware failure remains unresolved.

## What comes next

I do not consider the idea abandoned. I plan to revisit it with suitable alternative hardware and measured power conditions, establish reliable motor movement first, and then develop each mode separately before integrating them. The lessons from this prototype will guide my next builds.

[Development log](docs/DEVELOPMENT-LOG.md) · [Motor test record](docs/TEST-LOG.md) · [Implementation plan](docs/IMPLEMENTATION-PLAN.md) · [Architecture](docs/ARCHITECTURE.md)

[Design references](docs/REFERENCES.md) · [MIT license](LICENSE)
