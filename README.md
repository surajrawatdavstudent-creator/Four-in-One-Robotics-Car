# Four-in-One Robotics Car

A work-in-progress Arduino car designed to support line following, obstacle avoidance, wireless driving and switching between modes on one chassis. This repository records the design and bench experiments.

**Current result:** The motor did not turn during the initial Arduino Uno and L298N test. The cause remains unresolved. The four modes are planned.

[Development log](docs/DEVELOPMENT-LOG.md) · [Motor test record](docs/TEST-LOG.md) · [Implementation plan](docs/IMPLEMENTATION-PLAN.md)

## Planned modes

| Mode | Intended behavior |
| --- | --- |
| Obstacle avoidance | Use an ultrasonic distance reading to decide how to steer |
| Line following | Use reflectance sensors to follow a marked route |
| Wireless driving | Translate wireless commands into motor actions |
| Combined mode | Select between driving modes on the same chassis |

## System design

```mermaid
flowchart TD
    A[Mode selection] --> B[Controller]
    C[Distance and line sensors] --> B
    D[Wireless commands] --> B
    B --> E[Motor driver]
    E --> F[Left and right motors]
    B --> G[Debug output]
```

The early build uses an Arduino Uno, an L298N motor driver and geared DC motors. The [architecture](docs/ARCHITECTURE.md) covers the planned sensor and wireless interfaces.

## Next bench test

Establish repeatable control of one motor before integrating sensors. Record the wiring, supply conditions and observed output in the [test log](docs/TEST-LOG.md), then repeat the procedure for the second motor.

[Design references](docs/REFERENCES.md) · [MIT license](LICENSE)
