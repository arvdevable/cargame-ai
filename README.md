<!-- README.md -->

# Racing AI Environment API

A deterministic 2D racing environment engineered specifically as an observation-action simulation environment for external artificial intelligence controllers. This environment strictly separates simulation mechanics from decision making — it contains **no neural networks, machine learning algorithms, reinforcement learning policies, utility functions, or autonomous driving logic**. It simulates car physics, computes directional track geometry, performs raycasted distance sensing, detects collisions, and exposes clean, mathematically useful numerical state vectors.

---

## 1. Quickstart

### Installation

```bash
pip install pygame
```

### Running the Interactive Demo

```bash
python main.py
```

Keyboard controls for the human-driven vehicle:

| Key | Control |
|---|---|
| `W` / `Up` | Throttle forward |
| `S` / `Down` | Throttle reverse |
| `A` / `Left` | Steer left |
| `D` / `Right` | Steer right |
| `Space` | Brake |
| `Tab` | Toggle debug overlay (state metrics, heading, track direction, sensor rays) |
| `R` | Reset all vehicles to the starting grid |
| `Esc` | Exit application |

### Running the Headless AI Sandbox Example

```bash
python ai/main.py
```

---

## 2. System Architecture

```text
GAME WORLD
    │
    ▼
OBSERVATION
    │
    ▼
STATE (Numerical Dictionary)
    │
    ▼
EXTERNAL AI MOD / SCRIPT
    │
    ▼
ACTION (Clamped Dictionary)
    │
    ▼
CAR PHYSICS
    │
    ▼
GAME WORLD
```

The simulation environment answers **"What is happening?"** by exposing clean physical measurements. The external AI answers **"What should the car do?"** by returning control actions. The environment then updates the physics deterministically and returns the resulting state.

---

## 3. The External AI API (`environment.py`)

The `Environment` class provides a minimal four-method interface:

```python
from environment import Environment

env = Environment(render=False) # Set render=True for visual debugging
state = env.reset()

while True:
    action = external_ai.decide(state)
    env.apply_action(action)
    state = env.step()
```

### Methods

1. `env.reset()`: Resets the car to the starting line and returns the initial state dictionary.
2. `env.get_state()`: Returns the latest state dictionary without advancing simulation time.
3. `env.apply_action(action)`: Validates, clamps, and sets the active throttle, brake, and steering controls.
4. `env.step(dt=1/60)`: Advances physics by a deterministic fixed timestep and returns the new state dictionary.
5. `env.get_track_info()`: Returns track centerline points, total length, track width, start position, and finish line geometry.

---

## 4. Action Specification

The external controller sends actions as a dictionary of plain numerical values:

```python
action = {
    "throttle": 1.0,   # Range: -1.0 (full reverse) to +1.0 (full forward)
    "brake": 0.0,      # Range:  0.0 (no braking) to +1.0 (full brake force)
    "steering": 0.0    # Range: -1.0 (full left) to +1.0 (full right)
}
```

Missing keys default to `0.0`. Out-of-bounds values are automatically clamped to their respective valid ranges.

---

## 5. State Vector Specification

Every call to `env.get_state()`, `env.reset()`, or `env.step()` returns a plain dictionary containing 15 numeric, boolean, tuple, or list attributes:

```python
state = {
    "position": (x, y),
    "velocity": (vx, vy),
    "speed": speed,
    "signed_speed": signed_speed,
    "heading": heading,
    "progress": progress,
    "progress_delta": progress_delta,
    "continuous_progress": continuous_progress,
    "lap": lap,
    "track_direction": (dx, dy),
    "lateral_offset": lateral_offset,
    "angular_error": angular_error,
    "sensors": [s0, s1, s2, s3, s4, s5, s6],
    "collision": collision,
    "race_position": race_position
}
```

### Detailed State Field Reference

| Field | Type | Description |
|---|---|---|
| `position` | `(float, float)` | World coordinates `(x, y)` in pixels. The origin `(0, 0)` is at the top-left corner with $+X$ extending right and $+Y$ extending down. |
| `velocity` | `(float, float)` | World velocity vector `(vx, vy)` in pixels per second. |
| `speed` | `float` | Absolute physical speed magnitude $\sqrt{v_x^2 + v_y^2}$ in pixels per second ($\ge 0.0$). |
| `signed_speed` | `float` | Longitudinal speed component along car heading. Positive indicates forward motion; negative indicates reverse motion. |
| `heading` | `float` | Vehicle orientation in radians $[0, 2\pi)$. Angle $0.0$ points along $+X$, and angles rotate clockwise toward $+Y$. |
| `progress` | `float` | Normalized distance $[0.0, 1.0]$ traveled along the ordered track centerline within the current lap. |
| `progress_delta` | `float` | Change in `continuous_progress` since the previous simulation step. Positive values indicate forward progress along the track. |
| `continuous_progress` | `float` | Monotonically continuous race progress defined as $\text{lap} + \text{progress}$. Smoothly increments across finish line crossings (e.g., $0.99 \to 1.01$). |
| `lap` | `int` | Completed lap count. Increments only when crossing the finish line in the intended travel direction after completing the preceding lap segment. |
| `track_direction` | `(float, float)` | Normalized 2D tangent vector `(dx, dy)` of the nearest track centerline segment indicating intended legal travel direction. |
| `lateral_offset` | `float` | Signed perpendicular distance in pixels from the track centerline. Negative indicates vehicle is left of the track direction; positive indicates right. |
| `angular_error` | `float` | Smallest signed angular difference in radians $[-\pi, +\pi]$ between the vehicle's heading and the local track direction. $0.0$ indicates perfect alignment with the track. |
| `sensors` | `list[float]` | Array of 7 distance measurements fanned across the front semicircle $[-\pi/2, +\pi/2]$. Normalized from $0.0$ (touching track boundary) to $1.0$ (no boundary within maximum sensor range). |
| `collision` | `bool` | `True` when the vehicle's center point is outside the drivable road boundary ($|\text{lateral\_offset}| > \text{width} / 2$); `False` otherwise. |
| `race_position` | `int` | Integer standing of the vehicle in the race (1st, 2nd, etc.) dynamically ranked by `continuous_progress`. |

---

## 6. Direction-Aware Progress Geometry

Progress is computed by finding the closest segment along the ordered centerline $P_0 \to P_1 \to \dots \to P_n \to P_0$, orthogonally projecting the car position onto that segment, and calculating cumulative arc length from the starting grid:

$$\text{progress} = \frac{\text{arc\_length}}{\text{total\_track\_length}}$$

Because start and finish coordinates are physically adjacent on closed circuits, naive Euclidean distance to finish is strictly avoided. Reversing across the start line produces negative progress deltas rather than false forward lap gains.

---

## 7. Determinism and Timestepping

The simulation advances using a fixed timestep of $\Delta t = 1/60$s (`config.FIXED_DT`). Physics updates remain strictly deterministic regardless of whether rendering is enabled or running at different display refresh rates.
