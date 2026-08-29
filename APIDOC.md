<!-- APIDOC.md -->

# Racing AI Environment API Documentation

This document provides a comprehensive technical reference for the Racing AI Environment API. The environment is designed as a clean, deterministic simulation interface for external artificial intelligence controllers, evolutionary algorithms, reinforcement learning agents, and custom driving routines.

---

## 1. Overview and Core Philosophy

The simulation architecture maintains a strict separation between physical simulation and autonomous decision-making. The environment reports physical observations and evaluates vehicle dynamics, while external controllers consume state data and issue control actions.

```text
┌─────────────────────────────────────────────────────────┐
│                       GAME WORLD                        │
│   (Track Geometry, Vehicle Dynamics, Distance Rays)     │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼  Observation
┌─────────────────────────────────────────────────────────┐
│                   STATE DICTIONARY                      │
│        (15 Clean Numerical / Geometric Fields)          │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼  Query
┌─────────────────────────────────────────────────────────┐
│                  EXTERNAL AI CONTROLLER                 │
│         (Neural Net, RL Policy, Heuristic Script)       │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼  Action
┌─────────────────────────────────────────────────────────┐
│                   ACTION DICTIONARY                     │
│               (Throttle, Brake, Steering)               │
└────────────────────────────┬────────────────────────────┘
                             │
                             ▼  Execute
┌─────────────────────────────────────────────────────────┐
│                      CAR PHYSICS                        │
│            (Deterministic Timestep Update)              │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Environment Interface (`Environment`)

The `Environment` class in `environment.py` provides the primary interface for training and evaluating controllers.

```python
from environment import Environment

env = Environment(render=False)
```

### Constructor Parameters

- `render` (`bool`, default=`False`): When set to `True`, initializes a Pygame graphical window rendering track geometry, car bodies, distance sensor rays, and finish lines. When set to `False`, runs in headless mode suitable for fast training loops without display overhead.

### Methods

#### `env.reset() -> dict`
Resets the vehicle to the track's starting position and heading with zero initial speed and returns the initial state dictionary.

#### `env.get_state() -> dict`
Returns the current 15-attribute state dictionary representing the vehicle and track relationship without advancing the simulation clock.

#### `env.apply_action(action: dict) -> None`
Receives an action dictionary, validates and clamps the requested inputs, and applies them to the vehicle's actuators. Missing keys default to `0.0`.

#### `env.step(dt: float = 1/60) -> dict`
Advances the physics simulation by a fixed time increment `dt` (defaults to `config.FIXED_DT = 1/60`), updates sensors, checks collisions, evaluates directional progress, refreshes the rendering window if enabled, and returns the updated state dictionary.

#### `env.get_track_info() -> dict`
Returns track metadata including the ordered list of centerline coordinates `points`, total road `width`, cumulative `total_length`, `start_position`, `start_heading`, and `finish_line` coordinates.

#### `env.close() -> None`
Safely closes and cleans up graphical window resources if rendering was enabled.

---

## 3. Action Specification

Controllers send actions as a standard Python dictionary containing control values for throttle, braking, and steering.

```python
action = {
    "throttle": 1.0,   # float in [-1.0, 1.0]
    "brake": 0.0,      # float in [0.0, 1.0]
    "steering": 0.0    # float in [-1.0, 1.0]
}
```

### Actuator Attributes

| Key | Valid Range | Neutral Value | Physical Behavior |
|---|---|---|---|
| `throttle` | `[-1.0, 1.0]` | `0.0` | Positive values apply forward acceleration up to `MAX_SPEED`. Negative values engage reverse propulsion up to `MAX_REVERSE_SPEED`. |
| `brake` | `[0.0, 1.0]` | `0.0` | Applies braking deceleration opposing current velocity. Braking brings the vehicle to a halt and does not push it into reverse. |
| `steering` | `[-1.0, 1.0]` | `0.0` | Steers the front wheels. Negative values steer left; positive values steer right. Steering authority scales with forward speed to prevent spinning in place while stationary. |

Missing dictionary keys default to `0.0`. Numerical values outside valid limits are clamped without raising exceptions.

---

## 4. State Vector Specification

The state returned by `reset()`, `get_state()`, and `step()` contains 15 plain numerical, boolean, tuple, and list attributes.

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

### Field Definitions

| Field | Type | Unit / Range | Mathematical Definition / Description |
|---|---|---|---|
| `position` | `(float, float)` | Pixels | World-space coordinates $(x, y)$. Screen origin $(0, 0)$ is top-left, $+X$ points right, $+Y$ points down. |
| `velocity` | `(float, float)` | Pixels / sec | World-space velocity vector $(v_x, v_y)$ derived from vehicle speed and heading. |
| `speed` | `float` | Pixels / sec ($\ge 0.0$) | Absolute physical scalar speed $\|v\| = \sqrt{v_x^2 + v_y^2}$. |
| `signed_speed` | `float` | Pixels / sec | Longitudinal vehicle speed relative to heading. Positive indicates forward motion; negative indicates reverse. |
| `heading` | `float` | Radians $[0, 2\pi)$ | Orientation angle where $0.0$ points along $+X$ (right) and angles increase clockwise toward $+Y$ (down). |
| `progress` | `float` | Normalized $[0.0, 1.0]$ | Ratio of distance traveled along the ordered track centerline within the current lap to total track length. |
| `progress_delta` | `float` | Fraction / step | Difference in `continuous_progress` between the current step and the previous simulation step. |
| `continuous_progress` | `float` | Floating point ($\ge 0.0$) | Unwrapped cumulative progress across laps defined as $\text{lap} + \text{progress}$. Increments smoothly from $0.99 \to 1.01$. |
| `lap` | `int` | Integer ($\ge 0$) | Number of completed laps. Increments only upon crossing the finish line in the forward track direction. |
| `track_direction` | `(float, float)` | Unit Vector | Normalized 2D tangent $(d_x, d_y)$ of the closest track centerline segment pointing in the intended racing direction. |
| `lateral_offset` | `float` | Pixels | Signed perpendicular distance from the vehicle to the centerline. Negative values mean left of centerline; positive values mean right. |
| `angular_error` | `float` | Radians $[-\pi, +\pi]$ | Smallest signed angular difference between vehicle heading and local `track_direction`. $0.0$ indicates heading aligned with track. |
| `sensors` | `list[float]` | Normalized $[0.0, 1.0]$ | 7 distance sensor measurements fanned across the vehicle's front semicircle $[-\pi/2, +\pi/2]$. $0.0$ indicates touching road edge; $1.0$ indicates clear road. |
| `collision` | `bool` | Boolean | `True` when vehicle center is off-track ($|\text{lateral\_offset}| > \text{TRACK\_WIDTH} / 2$); `False` when within track boundaries. |
| `race_position` | `int` | Integer ($\ge 1$) | Current ranking in the race (1 for 1st place) determined by descending `continuous_progress`. |

---

## 5. Geometric and Mathematical Formulas

### Coordinate Conventions

- **Origin**: Top-left corner $(0, 0)$.
- **Axes**: $+X$ extends horizontally to the right, $+Y$ extends vertically downward.
- **Angles**: $0$ radians aligns with $(1, 0)$, $\pi/2$ aligns with $(0, 1)$, $\pi$ aligns with $(-1, 0)$, and $3\pi/2$ aligns with $(0, -1)$.

### Centerline Projection and Progress

For an ordered sequence of centerline points $P_0, P_1, \dots, P_{n-1}$, each segment connects $A = P_i$ to $B = P_{(i+1) \bmod n}$. The vehicle position $P$ is projected onto each segment:

$$t = \text{clamp}\left(\frac{(P - A) \cdot (B - A)}{\|B - A\|^2}, 0.0, 1.0\right)$$

$$\text{Closest Point } C = A + t (B - A)$$

The segment minimizing $\|P - C\|$ provides the local arc length:

$$\text{arc\_length} = \text{cumulative\_length}[i] + t \cdot \|B - A\|$$

$$\text{progress} = \frac{\text{arc\_length}}{\text{total\_track\_length}}$$

### Lateral Offset

Given the normalized segment tangent $T = (d_x, d_y)$ and offset vector $V = P - C$:

$$\text{lateral\_offset} = d_x \cdot V_y - d_y \cdot V_x$$

- $\text{lateral\_offset} < 0$: Car is positioned to the left of the racing line.
- $\text{lateral\_offset} = 0$: Car is exactly on the centerline.
- $\text{lateral\_offset} > 0$: Car is positioned to the right of the racing line.

### Angular Error

Let $\theta_{\text{track}} = \text{atan2}(d_y, d_x)$ and $\theta_{\text{car}}$ be the vehicle heading:

$$\text{angular\_error} = (\theta_{\text{car}} - \theta_{\text{track}} + \pi) \bmod 2\pi - \pi$$

- $\text{angular\_error} \in [-\pi, +\pi]$
- $0.0$: Car faces directly along the track direction.
- Positive: Car is turned clockwise (right) relative to the track tangent.
- Negative: Car is turned counterclockwise (left) relative to the track tangent.

### Distance Sensor Raycasting

Sensors fan out symmetrically across field-of-view $\Phi = \pi$ radians (180 degrees) with relative angle offsets:

$$\alpha_k = -\frac{\Phi}{2} + k \cdot \frac{\Phi}{N - 1}, \quad k \in \{0, 1, \dots, N-1\}$$

Each ray steps outward from vehicle position along heading angle $\theta_{\text{car}} + \alpha_k$ until reaching track boundary or maximum range $R_{\max} = 220\text{px}$. Sensor readings are normalized as:

$$\text{sensor}_k = \text{clamp}\left(\frac{\text{distance}_k}{R_{\max}}, 0.0, 1.0\right)$$

---

## 6. Physical Simulation Parameters

All constants are configured in `config.py`:

| Parameter | Value | Description |
|---|---|---|
| `FIXED_DT` | `1 / 60` sec | Physics simulation timestep. |
| `MAX_SPEED` | `320.0` px/s | Maximum forward linear speed. |
| `MAX_REVERSE_SPEED` | `140.0` px/s | Maximum reverse linear speed. |
| `ACCELERATION` | `260.0` px/s$^2$ | Forward acceleration rate at full throttle. |
| `BRAKE_FORCE` | `420.0` px/s$^2$ | Deceleration rate at full brake application. |
| `FRICTION` | `0.9` | Drag coefficient decaying velocity per second. |
| `STEERING_STRENGTH` | `2.6` rad/s | Maximum turning rate at full steering and full speed. |
| `MIN_STEERING_SPEED_FRACTION` | `0.15` | Minimum steering authority fraction to enable low-speed turning. |
| `TRACK_WIDTH` | `100` px | Total track drivable width. |
| `NUM_SENSORS` | `7` | Number of distance sensor rays. |
| `SENSOR_MAX_RANGE` | `220.0` px | Maximum raycast range for distance sensing. |
| `SENSOR_MARCH_STEP` | `4.0` px | Raycast marching step resolution. |

---

## 7. Complete Python AI Integration Example

```python
from environment import Environment

class SimpleAgent:
    def decide(self, state: dict) -> dict:
        # Example decision logic consuming numerical state
        steering = -state["angular_error"] * 0.8 - (state["lateral_offset"] / 50.0)
        return {
            "throttle": 0.8,
            "brake": 0.0,
            "steering": max(-1.0, min(1.0, steering))
        }

def run():
    env = Environment(render=False)
    agent = SimpleAgent()
    state = env.reset()

    for step in range(600):
        action = agent.decide(state)
        env.apply_action(action)
        state = env.step()

        if state["collision"]:
            print(f"Collision at step {step}! Continuous progress: {state['continuous_progress']:.3f}")

    env.close()

if __name__ == "__main__":
    run()
```
