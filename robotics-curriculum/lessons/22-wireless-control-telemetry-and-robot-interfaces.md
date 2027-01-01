# Lesson 22: Wireless Control, Telemetry, and Robot Interfaces

**Phase:** Connected robots  
**Duration:** About 2 hours  
**Goal:** Build BLE/Wi-Fi control and telemetry with fail-safes.

## Parts and tools

XIAO ESP32-S3, phone/laptop, VEX Controller for comparison, servos/motors

## 120-minute plan

### 0:00-0:15 — Concept and prediction

- State the mechanism/system question in one sentence.
- Sketch the expected motion, forces, signals, or data before building.
- Write one measurable prediction. Example: speed, force, distance, error, repeatability, or runtime.

### 0:15-1:00 — Guided build

Create a web or BLE control page for servo/robot commands, battery/status telemetry, and an emergency stop.

Build notes:

- Keep shafts supported on both sides where practical.
- Leave access to pins, cables, batteries, and fasteners.
- Photograph the build before testing.
- If using both kits, label Robot A and Test Rig/Robot B.

### 1:00-1:35 — Experiments

Measure latency, packet loss, reconnect behavior, and command timeout. Ensure motors stop when link drops.

Record at least three trials for any quantitative claim. Change one variable at a time.

### 1:35-1:50 — Challenge

Drive/control a mechanism wirelessly for 5 minutes with no uncommanded motion and a working stop.

### 1:50-2:00 — Review and notebook

- Compare result with prediction.
- Name the largest source of error or failure.
- Record one design change you would make with another hour.
- Save code, photos, measurements, and parts list using the lab notebook template.

## Checkpoint

Pass this lesson when the challenge is repeatable and you can explain **why** it works, not merely show that it worked once.

## Extension

Repeat the experiment with the second kit as an A/B comparison, or redesign the same function using a different mechanism/control method and compare mass, speed, force, reliability, and complexity.
