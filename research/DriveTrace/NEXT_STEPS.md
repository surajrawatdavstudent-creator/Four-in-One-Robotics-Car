# Independent follow-up: three-day extension

**Day 1 — reproduce.** Run the existing benchmark with the default seeds and then a new train/calibration/test split. Check whether the accuracy changes. Explain the motor equations and why command-only observations cannot identify a fault.

**Day 2 — challenge.** Design an alternative feature or classifier. For example, compare mean speed with motor acceleration during the transition, or add a group-level “mechanical resistance / uncertain” label to avoid overconfident distinction between shaft jam and high drag. Define the new method before checking its held-out results.

**Day 3 — document.** Report your own changes, results, comparison and limitations. Create a brief walkthrough in your own words. Record unknown-fault rejection and coverage, not just accuracy among accepted results.

Future hardware validation is a separate task requiring suitable supervised low-voltage equipment, measurements, and a working test setup. Do not claim that synthetic results are measurements or assume this model specifies appropriate power for the real motor.
