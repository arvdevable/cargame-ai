# config.py

import math

# Window and simulation display parameters.
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 700
FPS = 120

# The physics update always advances by a fixed amount of simulated time per step, which guarantees determinism regardless of the rendering framerate or computational load.
FIXED_DT = 1.0 / 60.0

# Fixed seed for any stochastic operations to ensure reproducibility across runs.
RANDOM_SEED = 1234

# Car physical parameters and motion constraints in pixels and radians.
MAX_SPEED = 320.0
MAX_REVERSE_SPEED = 140.0
ACCELERATION = 260.0
BRAKE_FORCE = 420.0
FRICTION = 0.9
STEERING_STRENGTH = 2.6
MIN_STEERING_SPEED_FRACTION = 0.15

CAR_LENGTH = 26
CAR_WIDTH = 14

# Track road width in pixels, where the car is considered off-track if its perpendicular distance from the centerline exceeds half this width.
TRACK_WIDTH = 100

# Collision behavior modes determine how physical penalties are applied when a car leaves the drivable asphalt surface.
COLLISION_BEHAVIOR = "penalty"
COLLISION_PENALTY_FACTOR = 0.85
AUTO_RESET_ON_COLLISION = True
RESET_AFTER_TICKS = 10

# Distance sensor array parameters configured to project rays across the forward field of view.
NUM_SENSORS = 7
SENSOR_FOV = math.radians(180)
SENSOR_MAX_RANGE = 220.0
SENSOR_MARCH_STEP = 4.0
