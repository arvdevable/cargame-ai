# sensors.py

import math
import config


class SensorArray:
    def __init__(
        self,
        number_of_sensors=config.NUM_SENSORS,
        fov=config.SENSOR_FOV,
        max_range=config.SENSOR_MAX_RANGE,
        march_step=config.SENSOR_MARCH_STEP
    ):
        self.number_of_sensors = number_of_sensors
        self.fov = fov
        self.max_range = max_range
        self.march_step = march_step
        self.relative_angles = self._compute_relative_angles()

    def _compute_relative_angles(self):
        n = self.number_of_sensors
        if n <= 1:
            return [0.0]

        start = -self.fov / 2
        step = self.fov / (n - 1)
        return [start + i * step for i in range(n)]

    def sense(self, position, heading, track):
        readings = []
        hit_points = []

        for rel_angle in self.relative_angles:
            angle = heading + rel_angle
            direction = (math.cos(angle), math.sin(angle))
            distance, point = self._cast_ray(position, direction, track)
            normalized = distance / self.max_range
            normalized = max(0.0, min(1.0, normalized))
            readings.append(normalized)
            hit_points.append(point)

        return readings, hit_points

    def _cast_ray(self, origin, direction, track):
        traveled = 0.0
        point = origin

        while traveled < self.max_range:
            point = (
                origin[0] + direction[0] * traveled,
                origin[1] + direction[1] * traveled
            )
            if track.is_off_track(point):
                return traveled, point
            traveled += self.march_step

        far_point = (
            origin[0] + direction[0] * self.max_range,
            origin[1] + direction[1] * self.max_range
        )
        return self.max_range, far_point
