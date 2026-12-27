# IsaacLabStarterLab

A tabletop pick-and-place teaching lab built on a real OpenUSD scene.
A deterministic CPU track runs anywhere; a GPU track runs Isaac Sim 6.0,
Isaac Lab 3.0 (PhysX + PPO) and ROS 2 Jazzy through the same message schema.
The CPU track is tested and measured; the GPU track runs a real 7-DOF PhysX arm
and completes 40 of 100 seeds on a physical 100-seed sweep. The CPU kinematic
100% is a logic check, not a physics result (see
[Validated vs not validated](#validated-vs-not-validated)).

The CPU track is built and tested on macOS arm64 with CPython 3.11, on a Mac
with no NVIDIA GPU and no ROS 2. The GPU track ran on RTX 4090 and L40S
machines rented from Runpod.

## Quickstart

Five commands from a clone to a graded `labcheck all` on the CPU track:

```bash
git clone https://github.com/AbhiramCommits/IsaacLabStarterLab.git IsaacLabStarterLab && cd IsaacLabStarterLab
python3.11 -m venv .venv && source .venv/bin/activate
make install
make lab-headless
labcheck all
```

`make lab-headless` generates the scene, a 200-seed domain-randomisation dataset,
a seed-7 episode, the perception evaluation and a 100-episode sweep, then grades
the artifacts. The owner cold run of these commands took 67 s on
CPython 3.11.14 and passed all 45 checks.

## Results

### GPU track — Isaac Sim 6.0 / PhysX (real physics)

| Metric | Measured value |
| --- | --- |
| Seed-7 episode | **SUCCESS**, 272 ticks, 4.533 s, green `Cube_01` in the bin |
| 100-seed sweep | **40/100 (40.00%)** |
| Failure codes | `TIMEOUT_DESCEND` 41, `TIMEOUT_TRANSFER` 11, `CUBE_NOT_IN_BIN` 7, `NO_DETECTION` 1 |
| Cycle time | mean 4.744 s, p95 7.733 s, max 7.833 s |
| Ticks | mean 284.66, max 470 |

These are real PhysX results: contact, friction, a physical gripper and a
rendered RGB camera. The CPU table below is the kinematic logic check; its
100/100 is not a physics claim. Source: `results/gpu/isaac_sweep.json` and
`results/gpu/seed_7/`.

### Pinhole vs RTX perception (same 200 DR scenes)

| Metric | Pinhole (CPU ray caster) | RTX (Isaac Sim 6.0) |
| --- | --- | --- |
| Pixel error, mean / p95 | 1.058 / 3.577 px | 2.968 / 4.767 px |
| 3D error, mean / p95 | 3.607 / 12.885 mm | 12.073 / 21.856 mm |
| Recall | 100.00% | 95.51% |
| Precision | 100.00% | 95.21% |
| Detections / TP / FP / FN | 979 / 979 / 0 / 0 | 982 / 935 / 47 / 44 |

Same labels, camera and cube layout; the RTX frames add shading, shadows and
anti-aliasing. The pixel/3D errors are computed on the unoccluded-centre subset
(840 pinhole, 336 RTX); many RTX visible centroids shift more than 5 px under
shading/occlusion. Source: `results/gpu/rtx_perception.json`. The gap is real and
is not hidden.

### CPU track — kinematic logic check (no physics)

<!-- RESULTS:START -->
| Metric | Measured value |
| --- | --- |
| Scene hash (seed 7) | `af653ff61a3791440124a0af7067aaabe5a483f9084ef00370c6fe92c7abab40` |
| Scene prim count | 46 |
| DR dataset | 200 frames, hash `e112f454d426badab50614ce74e4dcb418ad770417a62d841bf30775f9b9b4dc` |
| Pinhole pixel error (logic check) | mean 1.058 px, p95 3.577 px |
| Pinhole 3D error (logic check) | mean 3.607 mm, p95 12.885 mm |
| Pinhole recall / precision (logic check) | 100.00% / 100.00% |
| Kinematic episode success, 100 seeds (no physics) | 100/100 (100.00%); failures: none |
| Kinematic cycle time (no physics) | mean 5.165 s, p95 5.467 s |
| Per-stage timings | scene 0.06 s, dr 4.36 s, episode 0.33 s, perception_eval 11.20 s, episode_eval 30.16 s, labcheck 0.50 s |
| Determinism | 2 runs, 610 artifacts, hashes identical |
| Test suite | 145 tests, 0 failures, 88.20% statement coverage |
| CI jobs | test, lab, determinism, docker, gpu-isaac |
| Labcheck | PASS, 45 checks |
| Learner testing | 1 cold run, 2 issues filed, 2 fixed |

All values are read from the JSON files under `results/` and the committed dataset manifest by `scripts/collect_results.py`; the GPU track is not included.

<!-- RESULTS:END -->

The pinhole and kinematic rows are a **logic check**: they show that the scene,
message schema, detector and state machine are consistent. They are not physics
or camera-perception measurements. The GPU numbers above are separate: they come
from real Isaac Sim 6.0 / PhysX / RTX runs and real ROS 2 Jazzy nodes.

## ROS 2 transport (Isaac Sim 6.0 + ROS 2 Jazzy)

The simulator runs as a ROS 2 publisher on the 4090 pod; the controller and
perception nodes run as separate processes on real `rclpy` (ROS 2 Jazzy).

| Measurement | Result |
| --- | --- |
| Nodes | `/starter_lab_controller`, `/starter_lab_controller_bridge`, `/starter_lab_perception` |
| `/lab/joint_states` | 60.0 Hz |
| `/lab/rgb` (rendered, 640x480) | 8.2 Hz |
| `/lab/cmd_joint` while active | 6.38 Hz |
| Perception latency (image → detection) | mean 31.01 ms, p95 35.48 ms |
| Bag | 9.867 s, 1975 messages, 6 topics |

The transport is healthy, but the distributed pick does **not** reproduce the
lockstep result: seed 7 fails `TIMEOUT_HOME` at tick 181 over ROS 2 while the
in-process bus succeeds in 272 ticks / 4.533 s. The controller gains that are
stable in lockstep overshoot once a wall-clock 60 Hz timer and DDS latency sit
between sensor and actuator. The failure is recorded, not hidden. Source:
`results/gpu/ros2_transport.json`.

## Isaac Lab 3.0 + PPO

`IsaacLabStarterLab-PickPlace-v0` is a real `ManagerBasedRLEnv` task: the
articulation is the same flat 7-DOF arm the PhysX episodes use
(`usd/lab_arm.usda`, exported from `sim/arm_usd.py`), the table and bin come
from `usd/lab_task_seed7.usda`, and one 50 mm cube is spawned as a rigid body.
Actions are joint-position targets plus a binary gripper; observations are
joint position/velocity, the cube position, the gripper-to-cube vector and the
last action (24 dims). The arm starts with the tool tip 8.5 cm above the cube,
solved with the repo's inverse kinematics.

| Measurement | Result |
| --- | --- |
| Engine | Isaac Sim 6.0.1, Isaac Lab 3.0.0 (beta2 image), PhysX, rsl_rl 5.0.1 |
| Environments / steps | 32 / 3,840,000 |
| Throughput | mean 882 steps/s |
| Run | 2500 PPO iterations, 4394.21 s |
| Reaching reward | 0.048 → 0.72–0.87 |
| Grasping reward | 0.002 → 0.36 (peak 0.49) |
| Lifting reward | 0.012 → 0.46 (peak 4.71) |
| Placing reward | **0.0** |
| Success termination | **0.0 for all 2500 iterations** |

A scripted check proves the mechanics before any learning claim:
`scripts/isaac_lab_grasp_check.py` descends, closes the jaw and lifts, and the
cube rises from z=0.775 to z=0.851 with the jaw at 0.052 m.

So PPO learns to reach, grasp and lift the cube, and does not learn to carry it
to the bin: placing and success stay at zero across 3.84 M environment steps.
That is the honest boundary of this run.

An earlier 1500-iteration run could not grasp at all because the binary
gripper's open/close joint commands were swapped and the close travel left a
7.6 cm gap. That defect, the diagnosis and the fix are recorded in
`results/gpu/isaac_lab_ppo.json` under `previous_run`.

Source: `results/gpu/isaac_lab_ppo.json`.

## Validated vs not validated

Validated on the CPU track and the GPU pods:

- OpenUSD scene generation with a pinned cross-platform hash (46 prims).
- `KinematicSim`, the pinhole renderer and the in-process bus.
- `detect_cubes`, `PickPlaceController`, the 200-seed dataset and the
  100-episode sweep.
- `labcheck` (45 checks), the pytest suite, the Docker lab image and CI.
- The Isaac Sim 6.0 seed-7 PhysX pick and the 100-seed physical sweep
  (40/100; `results/gpu/isaac_sweep.json`).
- The pinhole vs RTX perception comparison on 200 DR-matched scenes
  (`results/gpu/rtx_perception.json`).
- The ROS 2 Jazzy transport: real nodes, 60 Hz joint states, 8.2 Hz RGB,
  ~31 ms perception latency and a recorded bag
  (`results/gpu/ros2_transport.json`).
- The Isaac Lab 3.0 task `IsaacLabStarterLab-PickPlace-v0`, a 2500-iteration
  PPO run at **882 steps/s**, and a scripted grasp that lifts the cube
  (`results/gpu/isaac_lab_ppo.json`).

Not validated:

- Pick-and-place **learning**. PPO learns to reach, grasp and lift (grasping
  0.36, lifting 0.46) but placing and success stay at 0 across 3.84 M steps.
  No policy success rate is claimed; the scripted check proves the task is
  mechanically solvable.
- The distributed ROS 2 pick. The transport works, but the controller fails
  `TIMEOUT_HOME` (see above).
- `docker/Dockerfile.isaac` as it is now. An image built from an earlier version
  of it was used for the runs above.

## How to run

### CPU track (works anywhere)

The quickstart above is the whole CPU track. `docs/LAB_GUIDE.md` walks through
the scene, the detector, the controller, the dataset and the grader.
`docs/LAB_GUIDE.md` and `docs/WALKTHROUGH.md` are the reading path.

### GPU track (measured on Runpod, not run in CI)

Both routes use the same code. The Docker route:

```bash
docker build -f docker/Dockerfile.isaac -t isaac-starter-lab:gpu .
docker run --rm -it --gpus all --network host \
  -e ACCEPT_EULA=Y -e PRIVACY_CONSENT=Y \
  -e LAB_BACKEND=isaac -e LAB_BRIDGE=ros2 \
  -v "$HOME/.cache/ov:/root/.cache/ov" \
  -v "$HOME/.cache/pip:/root/.cache/pip" \
  -v "$HOME/.cache/nvidia:/root/.cache/nvidia" \
  -v "$HOME/.local/share/ov:/root/.local/share/ov" \
  isaac-starter-lab:gpu
```

The no-Docker route, inside an Isaac Sim 6.0 container or pod:

```bash
bash scripts/setup_isaac_nodocker.sh
LAB_BACKEND=isaac LAB_BRIDGE=localbus lab-episode --seed 7 \
  --backend isaac --bridge localbus --out artifacts/episodes/gpu_seed_7
```

The setup script installs only Pillow and PyYAML into Isaac Sim's bundled
Python, without dependencies, so it does not replace Isaac Sim's `pxr` or
`numpy`. The canonical stage `usd/tabletop_seed7.usda` is committed.

The ROS 2 track runs the simulator as a topic publisher and the controller and
perception as separate `rclpy` processes:

```bash
# inside the pod, after installing ROS 2 Jazzy and building ros2_ws
source /opt/ros/jazzy/setup.bash
/usr/bin/python3 -m pip install --break-system-packages --no-deps -e .
(cd ros2_ws && colcon build --packages-select starter_lab)
bash scripts/run_ros2_distributed.sh 3600
```

`scripts/run_ros2_distributed.sh` starts `scripts/run_isaac_ros2.py`, waits for
a real `/lab/joint_states` message, then launches `controller_node` and
`perception_node`. Measured rates are in `results/gpu/ros2_transport.json`.

## Limitations

- The kinematic grasp is an attach rule, not contact physics. Its 100/100 is a
  logic check; the real physics rate is 40/100 under the same controller.
- Pinhole frames use flat shading and exact material colours; 100% detection is a
  logic check, not a camera result.
- The dataset hash is a same-environment self-consistency hash. The scene hash is
  the cross-machine pin.
- The GPU track runs on Isaac Sim 6.0 / PhysX / RTX / Isaac Lab and is
  measured. PPO trains but has not solved the task; the exact commands, the
  run and the errors are in [`docs/VERIFICATION.md`](docs/VERIFICATION.md).
- External human testers have not run the lab. The owner cold run is the only
  completed one.

## Learner testing

- Owner cold run: [`learner-testing/cold_runs/run_1.md`](learner-testing/cold_runs/run_1.md)
  — fresh clone, fresh venv, 67 s, `labcheck all` PASS 45.
- Protocol: [`learner-testing/PROTOCOL.md`](learner-testing/PROTOCOL.md)
- Tester table: [`learner-testing/TESTERS.md`](learner-testing/TESTERS.md) —
  external testers are listed as pending until real people complete a run.
- Remaining issue records: [`learner-testing/issues/`](learner-testing/issues/)

## Repository map

```text
src/isaac_starter_lab/   scene, sim, render, bridge, perception, controller, Isaac adapters
ros2_ws/src/starter_lab/ ROS 2 ament_python wrappers
tests/                   unit, end-to-end and determinism tests
scripts/                 headless lab, results, guide commands, GPU setup
usd/                     canonical tabletop_seed7.usda and expected hashes
results/                 measured JSON and the generated results table
docs/                    lab guide, verification status, walkthrough, diagrams
learner-testing/         protocol, cold run, issues, tester table
```

## What I learned

- **Passing without physics proves only the logic.** My kinematic track places the cube 100 times out of 100. With real contact
  and friction in PhysX it is 40 out of 100.
- **I should prove a task is possible before training on it.** My first PPO run could never grasp, because the gripper's open and
  close commands were swapped. A short scripted grasp test shows that kind of mistake at once.
- **A rising reward is not success.** PPO learned to reach, grasp and lift the cube, but after 3.84 million steps it had never
  placed it in the bin.
- **Timing is part of the controller.** The same pick that works in lockstep fails over ROS 2, because gains that were stable
  overshoot once there is real latency.
- **Rendering changes perception.** Moving from the simple camera to RTX frames raised the mean 3D error from 3.6 mm to 12.1 mm
  on the same scenes.

## Docs

- [Lab guide](docs/LAB_GUIDE.md) · [Walkthrough](docs/WALKTHROUGH.md) ·
  [Verification status](docs/VERIFICATION.md) ·
  [Diagrams](docs/diagrams/) · [Changelog](CHANGELOG.md)
