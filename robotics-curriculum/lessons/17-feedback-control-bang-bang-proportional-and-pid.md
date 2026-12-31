# Lesson 17: Feedback Control: Bang-Bang, Proportional, and PID

**Phase:** Control theory  
**Duration:** About 2 hours  
**Goal:** Tune closed-loop position, speed, and heading control; understand overshoot and steady-state error.

## Parts and tools

VEX drivetrain/arm, encoders, inertial sensor if Gen 2, data logging

## 120-minute plan

### 0:00-0:15 — Concept and prediction

- State the mechanism/system question in one sentence.
- Sketch the expected motion, forces, signals, or data before building.
- Write one measurable prediction. Example: speed, force, distance, error, repeatability, or runtime.

### 0:15-1:00 — Guided build

Implement bang-bang, P, PI, PD, and PID for an arm or drive distance. Plot or tabulate response.

Build notes:

- Keep shafts supported on both sides where practical.
- Leave access to pins, cables, batteries, and fasteners.
- Photograph the build before testing.
- If using both kits, label Robot A and Test Rig/Robot B.

### 1:00-1:35 — Experiments

Change gains one at a time. Test load changes, battery sag, friction, and integral windup. Add feedforward/gravity compensation.

Record at least three trials for any quantitative claim. Change one variable at a time.

### 1:35-1:50 — Challenge

Reach a target within tolerance in under 2 seconds with less than 10% overshoot.

### 1:50-2:00 — Review and notebook

- Compare result with prediction.
- Name the largest source of error or failure.
- Record one design change you would make with another hour.
- Save code, photos, measurements, and parts list using the lab notebook template.

## Checkpoint

Pass this lesson when the challenge is repeatable and you can explain **why** it works, not merely show that it worked once.

## Extension

Repeat the experiment with the second kit as an A/B comparison, or redesign the same function using a different mechanism/control method and compare mass, speed, force, reliability, and complexity.
