# car.py

import math
import config
from sensors import SensorArray


def _clamp(value, low, high):
    return max(low, min(high, value))


class Car:
    def __init__(self, x, y, heading=0.0, color=(220, 60, 60)):
        self.position = (float(x), float(y))
        self.heading = float(heading)
        self._internal_speed = 0.0
        self.speed = 0.0
        self.signed_speed = 0.0
        self.velocity = (0.0, 0.0)

        self.throttle = 0.0
        self.brake = 0.0
        self.steering = 0.0

        self.collision = False
        self.ticks_off_track = 0
        self.lap = 0
        self.progress = 0.0
        self.progress_delta = 0.0
        self.continuous_progress = 0.0
        self._previous_progress = 0.0
        self._previous_continuous_progress = 0.0

        self.track_direction = (1.0, 0.0)
        self.lateral_offset = 0.0
        self.angular_error = 0.0
        self.race_position = 1

        self.sensor_array = SensorArray()
        self.sensor_readings = [1.0] * self.sensor_array.number_of_sensors
        self.sensor_hit_points = [self.position] * self.sensor_array.number_of_sensors

        self.color = color
        self.length = config.CAR_LENGTH
        self.width = config.CAR_WIDTH

    def set_controls(self, throttle=0.0, brake=0.0, steering=0.0):
        self.throttle = _clamp(float(throttle), -1.0, 1.0)
        self.brake = _clamp(float(brake), 0.0, 1.0)
        self.steering = _clamp(float(steering), -1.0, 1.0)

    def apply_action(self, action):
        self.set_controls(
            throttle=action.get("throttle", 0.0),
            brake=action.get("brake", 0.0),
            steering=action.get("steering", 0.0)
        )

    def update(self, dt, track):
        self._update_physics(dt)
        self._update_collision(dt, track)
        self._update_track_metrics(track)
        self._update_sensors(track)

    def _update_physics(self, dt):
        self._internal_speed += self.throttle * config.ACCELERATION * dt

        if self.brake > 0.0 and self._internal_speed != 0.0:
            brake_amount = config.BRAKE_FORCE * self.brake * dt
            if abs(self._internal_speed) <= brake_amount:
                self._internal_speed = 0.0
            else:
                self._internal_speed -= brake_amount * (1.0 if self._internal_speed > 0 else -1.0)

        self._internal_speed *= max(0.0, 1.0 - config.FRICTION * dt)
        self._internal_speed = _clamp(self._internal_speed, -config.MAX_REVERSE_SPEED, config.MAX_SPEED)

        speed_fraction = abs(self._internal_speed) / config.MAX_SPEED if config.MAX_SPEED > 0 else 0.0
        speed_fraction = max(speed_fraction, config.MIN_STEERING_SPEED_FRACTION)
        speed_fraction = min(speed_fraction, 1.0)

        direction_sign = 1.0 if self._internal_speed >= 0 else -1.0
        self.heading += self.steering * config.STEERING_STRENGTH * speed_fraction * dt * direction_sign
        self.heading = self.heading % (2 * math.pi)

        vx = math.cos(self.heading) * self._internal_speed
        vy = math.sin(self.heading) * self._internal_speed
        self.velocity = (vx, vy)
        self.speed = math.hypot(vx, vy)
        self.signed_speed = self._internal_speed

        self.position = (
            self.position[0] + vx * dt,
            self.position[1] + vy * dt
        )

    def _update_collision(self, dt, track):
        off_track = track.is_off_track(self.position)
        self.collision = off_track

        if off_track:
            self.ticks_off_track += 1
            if config.COLLISION_BEHAVIOR == "stop":
                self._internal_speed = 0.0
                self.speed = 0.0
                self.signed_speed = 0.0
                self.velocity = (0.0, 0.0)
            elif config.COLLISION_BEHAVIOR == "penalty":
                self._internal_speed *= config.COLLISION_PENALTY_FACTOR
                self.speed = abs(self._internal_speed)
                self.signed_speed = self._internal_speed
                self.velocity = (
                    math.cos(self.heading) * self._internal_speed,
                    math.sin(self.heading) * self._internal_speed
                )
        else:
            self.ticks_off_track = 0

    def _update_track_metrics(self, track):
        info = track.closest_point_info(self.position)
        new_progress = info["progress"]
        self.track_direction = info["track_direction"]
        self.lateral_offset = info["lateral_offset"]
        self.angular_error = track.angular_error(self.heading, self.position)

        forward_motion = self.velocity[0] * self.track_direction[0] + self.velocity[1] * self.track_direction[1]

        if self._previous_progress > 0.75 and new_progress < 0.25 and forward_motion >= 0:
            self.lap += 1
        elif self._previous_progress < 0.25 and new_progress > 0.75 and forward_motion < 0:
            self.lap -= 1

        self.progress = new_progress
        self.continuous_progress = float(self.lap) + self.progress
        self.progress_delta = self.continuous_progress - self._previous_continuous_progress

        self._previous_progress = new_progress
        self._previous_continuous_progress = self.continuous_progress

    def _update_sensors(self, track):
        readings, hit_points = self.sensor_array.sense(
            self.position, self.heading, track
        )
        self.sensor_readings = readings
        self.sensor_hit_points = hit_points

    def get_sensor_readings(self):
        return list(self.sensor_readings)

    def get_state(self):
        return {
            "position": self.position,
            "velocity": self.velocity,
            "speed": self.speed,
            "signed_speed": self.signed_speed,
            "heading": self.heading,
            "progress": self.progress,
            "progress_delta": self.progress_delta,
            "continuous_progress": self.continuous_progress,
            "lap": self.lap,
            "track_direction": self.track_direction,
            "lateral_offset": self.lateral_offset,
            "angular_error": self.angular_error,
            "sensors": self.get_sensor_readings(),
            "collision": self.collision,
            "race_position": self.race_position
        }

    def reset(self, position, heading):
        self.position = (float(position[0]), float(position[1]))
        self.heading = float(heading)
        self._internal_speed = 0.0
        self.speed = 0.0
        self.signed_speed = 0.0
        self.velocity = (0.0, 0.0)
        self.throttle = 0.0
        self.brake = 0.0
        self.steering = 0.0
        self.collision = False
        self.ticks_off_track = 0
        self.lap = 0
        self.progress = 0.0
        self.progress_delta = 0.0
        self.continuous_progress = 0.0
        self._previous_progress = 0.0
        self._previous_continuous_progress = 0.0
        self.race_position = 1
