# Racing AI Environment API — State and Track Specification

## Purpose

This project is a racing-game environment intended to be controlled by an
external AI mod.

Gemini's job is ONLY to implement and expose the game/environment required by
the AI.

Gemini must NOT implement the AI itself.

Do not implement:

- neural networks
- machine learning
- evolutionary algorithms
- reinforcement learning
- incentive systems
- utility functions
- autonomous driving logic
- hard-coded driving behavior
- AI decision making

The external AI will consume the state exposed by this environment and return
control values.

The most important goal is to provide a **clean, mathematically useful,
direction-aware API**.

---

# 1. Core Architecture

The environment should follow:

```text
GAME WORLD
    │
    ▼
OBSERVATION
    │
    ▼
STATE
    │
    ▼
EXTERNAL AI MOD
    │
    ▼
ACTION
    │
    ▼
CAR PHYSICS
    │
    ▼
GAME WORLD
````

The game determines what is physically happening.

The AI determines what it wants the car to do.

Do not mix these responsibilities.

---

# 2. Final State Variables

The AI should ultimately receive the following main state variables.

```text
STATE
├── position
├── velocity
├── speed
├── heading
├── progress
├── progress_delta
├── lap
├── collision
├── sensors
├── track_direction
├── lateral_offset
├── angular_error
└── race_position
```

Each variable should be a plain numerical value, tuple, boolean, or list.

Do not expose game-engine-specific objects.

---

# 3. position

```text
position
├── x
└── y
```

### Description

The car's position in world/track coordinates.

```text
position = (x, y)
```

This is the raw physical position of the vehicle.

The AI may use this for geometric reasoning, but it should NOT be expected
to determine track progress directly from `x` or `y`.

This is especially important because the start and finish of a closed track
may be physically close to each other.

---

# 4. velocity

```text
velocity
├── vx
└── vy
```

### Description

The car's current velocity vector.

```text
velocity = (vx, vy)
```

This represents movement in world coordinates.

Velocity should be derived from the actual physics state.

---

# 5. speed

```text
speed
└── velocity
```

### Calculation

Calculate speed from the magnitude of velocity:

```text
speed = sqrt(vx² + vy²)
```

If reverse motion needs to be distinguishable, additionally expose signed
longitudinal speed:

```text
signed_speed = dot(velocity, forward_vector)
```

Recommended:

```text
speed       = absolute physical speed
signed_speed = forward/reverse speed relative to car heading
```

Do not make the AI infer reverse movement from raw velocity.

---

# 6. heading

```text
heading
├── car rotation
└── forward direction
```

### Description

The direction the front of the car is facing.

Represent it as an angle in radians.

Also make it possible to derive a normalized forward vector:

```text
forward = (
    cos(heading),
    sin(heading)
)
```

The exact coordinate convention must be documented.

---

# 7. progress

```text
progress
├── position
├── track centerline
├── track direction
└── closest valid point on centerline
```

### Description

`progress` is the most important track-related variable.

It represents how far the car has traveled **along the intended direction of
the track**, rather than simply measuring distance from the starting point.

Recommended normalized range:

```text
0.0 = start
0.25 = quarter lap
0.50 = halfway
0.75 = three quarters
1.0 = one complete lap
```

For a multi-lap race, either:

```text
lap = current lap
progress = progress within current lap
```

or expose a continuous race progress separately.

---

# 8. IMPORTANT: Direction-aware progress

The track is a closed loop.

Therefore the physical start and finish positions may be close together:

```text
                 FINISH
                   │
                   │
             ┌─────┘
             │
             │
             └─────┐
                   │
                 START
```

A naive implementation based on Euclidean distance or nearest-point
distance can create a serious problem.

For example:

```text
START
  ↑
  │
FINISH
```

The AI could discover that moving backwards across the nearby finish area
appears to increase some naive "distance to finish" measurement.

This MUST NOT happen.

Progress must be based on the **ordered track centerline**.

---

# 9. Track Representation

Represent the racing line / centerline as an ordered sequence of points:

```text
P0 → P1 → P2 → P3 → ... → Pn → P0
```

The order represents the legal direction of travel.

Each segment therefore has a known forward direction:

```text
Pi → Pi+1
```

The final segment connects:

```text
Pn → P0
```

The track should store cumulative distance along this ordered path.

For example:

```text
P0 cumulative distance = 0
P1 cumulative distance = 100
P2 cumulative distance = 180
P3 cumulative distance = 250
...
```

Then the total track length is:

```text
TRACK_LENGTH
```

---

# 10. Calculating progress from position

Given the car's position:

```text
(x, y)
```

find the closest point on the track centerline.

However, do NOT simply calculate:

```text
distance(car, start)
```

Instead:

1. Find the closest centerline segment.
2. Project the car position onto that segment.
3. Determine the distance along the ordered centerline to the projected point.
4. Divide by total track length.

Conceptually:

```text
progress_distance
=
distance traveled along centerline from START
```

Then:

```text
progress =
progress_distance / track_length
```

This gives a directional position on the track.

---

# 11. Preventing Backwards Progress Exploits

The environment must distinguish:

```text
moving forward along the track
```

from:

```text
moving backward along the track
```

Do not allow a car to gain race progress merely because it moves closer to the
physical coordinates of the finish line.

Use the ordered centerline direction.

For the current centerline segment, calculate:

```text
track_direction
```

and compare it with the car's velocity.

For example:

```text
forward_motion =
dot(velocity, track_direction)
```

Interpretation:

```text
positive → moving approximately with the track
negative → moving approximately against the track
```

The environment may expose this value as:

```text
forward_velocity
```

or:

```text
track_speed
```

Do not silently turn backwards movement into forward progress.

---

# 12. Progress Wrapping

Because the track is circular:

```text
0.99 → 1.00 → 0.00
```

must represent continuous forward movement across the finish line.

Do not interpret:

```text
0.99 → 0.00
```

as the car suddenly moving backwards.

Internally, track progress should therefore preferably have a continuous form:

```text
continuous_progress
```

For example:

```text
0.95
0.97
0.99
1.01
1.03
```

while normalized lap progress can remain:

```text
0.95
0.97
0.99
0.01
0.03
```

Recommended exposed variables:

```text
progress
lap
continuous_progress
```

where:

```text
continuous_progress = lap + normalized_progress
```

Example:

```text
lap = 2
progress = 0.37
continuous_progress = 2.37
```

This makes race progression unambiguous.

---

# 13. progress_delta

```text
progress_delta
├── current progress
└── previous progress
```

### Description

Expose how much progress the car made during the previous simulation step.

Conceptually:

```text
progress_delta =
current_continuous_progress - previous_continuous_progress
```

This is extremely useful for the external AI.

It allows the AI to distinguish:

```text
"I am moving"
```

from:

```text
"I am actually making progress around the track."
```

Do not allow a backwards movement to produce positive progress.

---

# 14. lap

```text
lap
└── direction-aware finish-line crossing
```

### Description

The current completed lap count.

Increment the lap only when the car crosses the finish line in the intended
track direction.

Do NOT increment a lap simply because the car crosses the physical finish
line from the wrong direction.

This prevents the AI from exploiting the fact that the start and finish
positions are close together.

---

# 15. track_direction

```text
track_direction
├── centerline segment
└── local tangent
```

### Description

The direction in which the track is traveling at the car's current position.

Represent it as a normalized 2D vector:

```text
track_direction = (dx, dy)
```

where:

```text
sqrt(dx² + dy²) = 1
```

This allows the AI to compare the car's heading and velocity to the intended
track direction.

---

# 16. lateral_offset

```text
lateral_offset
├── car position
├── nearest centerline point
└── track direction
```

### Description

The signed distance from the car to the track centerline.

Example:

```text
negative → left of centerline
0        → on centerline
positive → right of centerline
```

The sign convention must be documented and remain consistent.

This is useful for determining where the car is relative to the racing line.

---

# 17. angular_error

```text
angular_error
├── car heading
└── track_direction
```

### Description

The smallest signed angular difference between:

```text
car heading
```

and:

```text
track direction
```

For example:

```text
0 radians
```

means the car is facing exactly along the track.

A positive or negative value indicates that the car is facing away from the
track direction.

Normalize it to:

```text
-pi ... +pi
```

---

# 18. sensors

```text
sensors
├── sensor 0
├── sensor 1
├── sensor 2
├── ...
└── sensor N
```

### Description

Distance measurements from the car to nearby track boundaries.

The number of sensors must be configurable.

Default:

```text
7 sensors
```

They should be distributed across a configurable field of view in front of
the vehicle.

For example:

```text
          \   |   /
           \  |  /
            \ | /
             \|/
              🚗
```

Each sensor should return a normalized value.

Recommended:

```text
0.0 = boundary touching / extremely close
1.0 = no boundary within maximum sensor range
```

The normalization convention must remain consistent.

---

# 19. collision

```text
collision
└── car-track collision state
```

### Description

Boolean indicating whether the car is currently colliding with or outside
the valid racing surface.

```text
True
False
```

Do not convert collision into an AI penalty.

The AI will decide how it values collision risk.

The environment only reports what happened.

---

# 20. race_position

```text
race_position
├── progress
├── lap
└── other cars
```

### Description

Optional race-order information.

If multiple cars are supported, expose each car's continuous progress and allow
race position to be calculated.

Example:

```text
AI continuous progress = 0.72
Opponent A = 0.81
Opponent B = 0.63
```

Then:

```text
Opponent A → ahead
Opponent B → behind
```

This is preferable to comparing raw `(x, y)` coordinates.

---

# 21. Recommended Final State Object

The external AI should receive something conceptually equivalent to:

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

    "sensors": [
        sensor_0,
        sensor_1,
        sensor_2,
        sensor_3,
        sensor_4,
        sensor_5,
        sensor_6
    ],

    "collision": collision,

    "race_position": race_position
}
```

All values must be plain Python-compatible data.

No engine objects.

No rendering objects.

No references to internal game objects.

---

# 22. Action API

The external AI controls the vehicle using:

```python
action = {
    "throttle": 0.0,
    "brake": 0.0,
    "steering": 0.0
}
```

Ranges:

```text
throttle:
-1.0 = full reverse
 0.0 = no throttle
+1.0 = full forward

brake:
0.0 = no brake
1.0 = full brake

steering:
-1.0 = full left
 0.0 = straight
+1.0 = full right
```

The environment should clamp invalid values.

The environment must NOT interpret the action intelligently.

For example:

```text
AI says steering = 0.7
```

The environment should simply apply:

```text
steering = 0.7
```

It must not decide that:

```text
"0.7 seems dangerous, therefore I will reduce it."
```

Physics and safety consequences belong to the simulation.

---

# 23. Simulation API

Expose a minimal environment API.

Conceptually:

```python
environment.reset()

state = environment.get_state()

environment.apply_action(action)

state = environment.step()
```

The external AI should be able to run:

```python
state = environment.reset()

while True:

    action = ai.decide(state)

    environment.apply_action(action)

    state = environment.step()
```

The environment should never call the AI internally.

---

# 24. Fixed Timestep

Use a deterministic simulation timestep.

Recommended:

```text
1 / 60 second
```

The AI should not depend on rendering FPS.

Physics should use the simulation timestep.

Rendering should be separate.

---

# 25. Headless Mode

The environment must support running without rendering.

Example:

```python
env = Environment(render=False)
```

This is important because the external AI may need to run thousands or millions
of simulation steps without rendering every frame.

Also provide:

```python
env = Environment(render=True)
```

for debugging.

---

# 26. Debug Mode

When enabled, display:

```text
speed
signed speed
progress
continuous progress
lap
lateral offset
angular error
collision
sensor values
```

Also render:

```text
sensor rays
track centerline
car heading
track direction
```

This is particularly important for debugging the direction-aware progress
system.

---

# 27. Critical Track Requirement

The track MUST NOT use raw Euclidean distance to the finish line as its
definition of progress.

Bad:

```text
progress = distance_from_start / total_distance
```

Bad:

```text
progress = distance_to_finish
```

Bad:

```text
progress = closest_distance_to_finish_line
```

Good:

```text
position
    ↓
nearest centerline segment
    ↓
projection onto segment
    ↓
distance along ordered centerline
    ↓
continuous track progress
```

The track is an ordered path, not merely a shape.

---

# 28. Direction Validation

The environment should know the intended travel direction at every point of
the track.

Use the centerline tangent.

At each update, determine:

```text
forward_velocity =
dot(velocity, track_direction)
```

This should be exposed to the AI, either directly or through
`signed_speed` / `progress_delta`.

A car moving against the track direction must not gain progress.

---

# 29. Finish Line

The finish line should be directional.

A lap is completed only when:

1. The car crosses the finish line.
2. The crossing occurs in the intended direction.
3. The car has reached the appropriate preceding progress region.

Do not count repeated back-and-forth crossings of the finish line as laps.

---

# 30. No AI Logic

The following are explicitly outside the scope of this project:

```text
"if wall is close, turn"
"if speed is high, brake"
"if behind opponent, accelerate"
"choose safest action"
"choose fastest action"
"calculate incentives"
"calculate rewards"
"learn weights"
"train neural network"
"evolve controller"
```

The environment reports the situation.

The external AI interprets it.

---

# 31. Design Principle

The environment should answer:

> "What is happening?"

The AI should answer:

> "What should I do?"

The environment then answers:

> "Here is what happened after you did that."

In mathematical form:

```text
state_t
   │
   ▼
AI
   │
   ▼
action_t
   │
   ▼
environment
   │
   ▼
state_(t+1)
```

The environment must remain neutral.

---

# 32. Final Deliverables

Provide:

1. A working racing environment.
2. A clean external-AI API.
3. Direction-aware track progress.
4. Correct lap counting.
5. Normalized distance sensors.
6. Car physics.
7. Collision detection.
8. Headless simulation support.
9. Optional rendering/debugging.
10. Documentation describing every state and action variable.
11. A small example demonstrating an external controller driving the car
    without implementing any actual AI.

The example controller may simply return constant or manually chosen actions
for API testing.

Do NOT implement the actual AI.

The resulting environment should be suitable for a separately developed
Incentive-based AI system.

````

### The important change here

I would **absolutely not make `position` responsible for progress**.

Position is:

\[
(x,y)
\]

That's just **"where the fuck am I in the world?"**

Progress is:

\[
\boxed{\text{distance traveled along the ordered track}}
\]

That's **"where am I in the race?"**

Those are fundamentally different.

So if the track looks like:

```text
                 FINISH
                    ↓
              ┌─────●
             /       \
            /         \
           |           |
            \         /
             \───────●
                    ↑
                  START
````

the two points can be 5 pixels apart while being **99% of a lap apart in track progress**.

The AI should see something like:

```text
position:
    (512, 203)

progress:
    0.98

track_direction:
    (-0.2, 0.98)
```

If it turns around and drives physically toward the nearby start line, its **world position changes**, but its **directional progress goes backward**.

That's exactly the distinction we need.

And `continuous_progress` is the really nice bit:

```text
0.97
0.98
0.99
1.00
1.01
1.02
```

rather than:

```text
0.97
0.98
0.99
0.00   ← "WHAT THE FUCK JUST HAPPENED"
0.01
```

