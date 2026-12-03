# Development Log

This file records the work completed so far and the lessons learned. Exact dates were not recorded for the early experiments, so no dates have been invented.

## Initial goal

The original idea was to develop a single car with four capabilities: obstacle avoidance, line following, person following, and wireless manual control, integrated through selectable modes.

## Early hardware work

The first development period involved working with and learning about:

- Arduino Uno and basic sketch uploading
- L298N motor-driver terminals and control inputs
- DC geared motors and motor polarity
- Jumper caps and driver enable connections
- Shared ground between the controller and motor driver
- Soldering wires to motor terminals
- The signal path from a microcontroller to a motor driver

The builder reported spending roughly 25 days on this attempt. The exact day-by-day timeline was not maintained.

## Motor integration attempt

The motor and L298N were connected for a basic movement test. The Arduino control pins were connected to the driver's input pins, and a common ground was used between the Arduino and driver.

The motor did not rotate during the test. Basic test code was also tried, but the system still did not produce the expected movement.

The cause remains unknown. Without measurements that isolate the power supply, driver, motor, and control signals, it would not be accurate to say that a particular component was definitely defective.

## What was learned

The attempt provided practical exposure to reading motor-driver labels, understanding the signal path, using a shared ground, working with motor wires and soldering, separating a design into subsystems, and documenting a failed test without claiming success.

## Current position

The integrated robot is not complete. Reliable motor movement has not yet been demonstrated, so the higher-level modes remain planned.

The next development effort should establish a known and repeatable motor-control result before adding more features.

## 2026-12-03 — Retrospective on the latest troubleshooting phase

**Goal:** Make one geared motor respond reliably before integrating the four intended modes.

**Setup:** Arduino Uno, L298N, HC-SR04, breadboard, jumper wires, geared motor, USB logic supply and a AAA battery holder for motor power. All three driver jumper caps were removed in the later setup. A chassis was also assembled.

**Result:** After roughly 15 days of this latest troubleshooting phase, several wiring and firmware variations, a motor-only test and a test of both driver channels, motor movement still was not achieved. Successful uploads, serial motor commands and obstacle-detection messages were observed. No motor output or loaded supply voltage was measured.

**Lessons:** I learned soldering specifically for this build because several components arrived unpinned. I studied the motor driver's pin functions and direction/speed control, built a chassis, and developed patience and a better understanding of system-level debugging. The project failed as an integrated prototype, but the learning was substantial.

**Next step:** Pause this exact hardware configuration and revisit the idea with suitable alternative components and a measured, independently validated drive subsystem.

## Update format

For future entries, use this structure:

### YYYY-MM-DD — Short title

**Goal:** What was being tested?

**Setup:** Which board and components were used?

**Result:** What happened?

**Conclusion:** What can be said from this test, and what remains uncertain?

**Next step:** What will be tested next?
