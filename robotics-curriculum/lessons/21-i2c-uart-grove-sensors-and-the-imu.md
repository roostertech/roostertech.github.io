# Lesson 21: I2C, UART, Grove Sensors, and the IMU

**Phase:** Interfaces and estimation  
**Duration:** About 2 hours  
**Goal:** Read digital sensors, handle addresses/buses, filter noise, and fuse motion data.

## Parts and tools

XIAO Robot Board IMU/Grove ports, optional Grove ToF/color sensor, VEX sensors for comparison

## 120-minute plan

### 0:00-0:15 — Concept and prediction

- State the mechanism/system question in one sentence.
- Sketch the expected motion, forces, signals, or data before building.
- Write one measurable prediction. Example: speed, force, distance, error, repeatability, or runtime.

### 0:15-1:00 — Guided build

Read IMU acceleration/gyro, calibrate bias, estimate tilt/heading, and log data. Add an I2C distance/color sensor if available.

Build notes:

- Keep shafts supported on both sides where practical.
- Leave access to pins, cables, batteries, and fasteners.
- Photograph the build before testing.
- If using both kits, label Robot A and Test Rig/Robot B.

### 1:00-1:35 — Experiments

Compare raw, moving-average, complementary-filter, and gyro-integration results. Test vibration and magnetic/heading drift.

Record at least three trials for any quantitative claim. Change one variable at a time.

### 1:35-1:50 — Challenge

Report tilt within 3 degrees at rest and detect a bump/turn event reliably.

### 1:50-2:00 — Review and notebook

- Compare result with prediction.
- Name the largest source of error or failure.
- Record one design change you would make with another hour.
- Save code, photos, measurements, and parts list using the lab notebook template.

## Checkpoint

Pass this lesson when the challenge is repeatable and you can explain **why** it works, not merely show that it worked once.

## Extension

Repeat the experiment with the second kit as an A/B comparison, or redesign the same function using a different mechanism/control method and compare mass, speed, force, reliability, and complexity.
