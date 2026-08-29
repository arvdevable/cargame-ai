# test_api.py

import math
import unittest
import config
from track import Track, create_default_track
from car import Car
from sensors import SensorArray
from environment import Environment


class TestRacingEnvironmentAPI(unittest.TestCase):
    def setUp(self):
        self.track = create_default_track()
        self.car = Car(*self.track.start_position, heading=self.track.start_heading)

    def test_state_dictionary_keys(self):
        expected_keys = {
            "position",
            "velocity",
            "speed",
            "signed_speed",
            "heading",
            "progress",
            "progress_delta",
            "continuous_progress",
            "lap",
            "track_direction",
            "lateral_offset",
            "angular_error",
            "sensors",
            "collision",
            "race_position"
        }
        state = self.car.get_state()
        self.assertEqual(set(state.keys()), expected_keys)
        self.assertIsInstance(state["position"], tuple)
        self.assertEqual(len(state["position"]), 2)
        self.assertIsInstance(state["velocity"], tuple)
        self.assertEqual(len(state["velocity"]), 2)
        self.assertIsInstance(state["speed"], float)
        self.assertIsInstance(state["signed_speed"], float)
        self.assertIsInstance(state["heading"], float)
        self.assertIsInstance(state["progress"], float)
        self.assertIsInstance(state["progress_delta"], float)
        self.assertIsInstance(state["continuous_progress"], float)
        self.assertIsInstance(state["lap"], int)
        self.assertIsInstance(state["track_direction"], tuple)
        self.assertEqual(len(state["track_direction"]), 2)
        self.assertIsInstance(state["lateral_offset"], float)
        self.assertIsInstance(state["angular_error"], float)
        self.assertIsInstance(state["sensors"], list)
        self.assertEqual(len(state["sensors"]), config.NUM_SENSORS)
        self.assertIsInstance(state["collision"], bool)
        self.assertIsInstance(state["race_position"], int)

    def test_track_direction_vector_normalized(self):
        for pt in self.track.points:
            direction = self.track.track_direction(pt)
            mag = math.hypot(direction[0], direction[1])
            self.assertAlmostEqual(mag, 1.0, places=5)

    def test_lateral_offset_signs(self):
        start_pt = self.track.points[0]
        tangent = self.track.track_direction(start_pt)
        track_angle = math.atan2(tangent[1], tangent[0])

        right_normal = (
            math.cos(track_angle + math.pi / 2),
            math.sin(track_angle + math.pi / 2)
        )
        right_pt = (
            start_pt[0] + right_normal[0] * 10.0,
            start_pt[1] + right_normal[1] * 10.0
        )
        left_pt = (
            start_pt[0] - right_normal[0] * 10.0,
            start_pt[1] - right_normal[1] * 10.0
        )

        offset_center = self.track.lateral_offset(start_pt)
        offset_right = self.track.lateral_offset(right_pt)
        offset_left = self.track.lateral_offset(left_pt)

        self.assertAlmostEqual(offset_center, 0.0, places=2)
        self.assertGreater(offset_right, 0.0)
        self.assertLess(offset_left, 0.0)

    def test_angular_error_range_and_alignment(self):
        start_pt = self.track.points[0]
        direction = self.track.track_direction(start_pt)
        track_angle = math.atan2(direction[1], direction[0])

        aligned_error = self.track.angular_error(track_angle, start_pt)
        self.assertAlmostEqual(aligned_error, 0.0, places=5)

        right_error = self.track.angular_error(track_angle + 0.5, start_pt)
        self.assertAlmostEqual(right_error, 0.5, places=5)

        left_error = self.track.angular_error(track_angle - 0.5, start_pt)
        self.assertAlmostEqual(left_error, -0.5, places=5)

    def test_action_clamping(self):
        self.car.apply_action({"throttle": 2.5, "brake": -1.0, "steering": 5.0})
        self.assertEqual(self.car.throttle, 1.0)
        self.assertEqual(self.car.brake, 0.0)
        self.assertEqual(self.car.steering, 1.0)

        self.car.apply_action({"throttle": -2.0, "brake": 2.0, "steering": -3.0})
        self.assertEqual(self.car.throttle, -1.0)
        self.assertEqual(self.car.brake, 1.0)
        self.assertEqual(self.car.steering, -1.0)

    def test_lap_increment_on_finish_line_crossing(self):
        n = len(self.track.points)
        last_pt = self.track.points[n - 1]
        first_pt = self.track.points[0]
        second_pt = self.track.points[1]

        self.car.position = last_pt
        self.car.heading = self.track._heading_of_segment(n - 1)
        self.car._internal_speed = 50.0
        self.car.velocity = (
            math.cos(self.car.heading) * self.car._internal_speed,
            math.sin(self.car.heading) * self.car._internal_speed
        )
        self.car._update_track_metrics(self.track)
        self.assertGreater(self.car.progress, 0.8)
        self.assertEqual(self.car.lap, 0)

        self.car.position = second_pt
        self.car.heading = self.track._heading_of_segment(1)
        self.car.velocity = (
            math.cos(self.car.heading) * self.car._internal_speed,
            math.sin(self.car.heading) * self.car._internal_speed
        )
        self.car._update_track_metrics(self.track)
        self.assertLess(self.car.progress, 0.2)
        self.assertEqual(self.car.lap, 1)
        self.assertGreater(self.car.continuous_progress, 1.0)
        self.assertGreater(self.car.progress_delta, 0.0)

    def test_sensor_normalization(self):
        sensors = SensorArray()
        readings, hit_points = sensors.sense(
            self.track.start_position, self.track.start_heading, self.track
        )
        self.assertEqual(len(readings), config.NUM_SENSORS)
        for reading in readings:
            self.assertGreaterEqual(reading, 0.0)
            self.assertLessEqual(reading, 1.0)

    def test_environment_track_metadata(self):
        env = Environment(render=False)
        info = env.get_track_info()
        self.assertIn("points", info)
        self.assertIn("width", info)
        self.assertIn("total_length", info)
        self.assertIn("start_position", info)
        self.assertIn("start_heading", info)
        self.assertIn("finish_line", info)
        self.assertGreater(info["total_length"], 0.0)


if __name__ == "__main__":
    unittest.main()
