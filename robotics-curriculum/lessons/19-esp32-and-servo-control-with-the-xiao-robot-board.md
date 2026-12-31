# Lesson 19: ESP32 and Servo Control with the XIAO Robot Board

**Phase:** Custom electronics  
**Duration:** About 2 hours  
**Goal:** Use GPIO, PWM, servo pulse width, power rails, and safe servo wiring.

## Parts and tools

Seeed XIAO Robot Board, MG90S servos, Dupont jumpers, USB-C, printed servo mount

## 120-minute plan

### 0:00-0:15 — Concept and prediction

- State the mechanism/system question in one sentence.
- Sketch the expected motion, forces, signals, or data before building.
- Write one measurable prediction. Example: speed, force, distance, error, repeatability, or runtime.

### 0:15-1:00 — Guided build

Blink/status LED, sweep one servo, build a two-servo pan-tilt or gripper, and map pulse width to angle.

Build notes:

- Keep shafts supported on both sides where practical.
- Leave access to pins, cables, batteries, and fasteners.
- Photograph the build before testing.
- If using both kits, label Robot A and Test Rig/Robot B.

### 1:00-1:35 — Experiments

Measure servo current/stall behavior cautiously, jitter, deadband, and brownouts. Separate logic and servo power if needed.

Record at least three trials for any quantitative claim. Change one variable at a time.

### 1:35-1:50 — Challenge

Control a gripper from serial/Wi-Fi/BLE commands with calibrated open/close positions.

### 1:50-2:00 — Review and notebook

- Compare result with prediction.
- Name the largest source of error or failure.
- Record one design change you would make with another hour.
- Save code, photos, measurements, and parts list using the lab notebook template.

## Checkpoint

Pass this lesson when the challenge is repeatable and you can explain **why** it works, not merely show that it worked once.

## Extension

Repeat the experiment with the second kit as an A/B comparison, or redesign the same function using a different mechanism/control method and compare mass, speed, force, reliability, and complexity.
