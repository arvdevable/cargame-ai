# track.py

import math
import config


def _distance(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def _closest_point_on_segment(p, a, b):
    ax, ay = a
    bx, by = b
    px, py = p

    abx, aby = bx - ax, by - ay
    seg_len_sq = abx * abx + aby * aby

    if seg_len_sq == 0:
        return a, 0.0, _distance(p, a)

    t = ((px - ax) * abx + (py - ay) * aby) / seg_len_sq
    t = max(0.0, min(1.0, t))

    closest = (ax + t * abx, ay + t * aby)
    return closest, t, _distance(p, closest)


class Track:
    def __init__(self, centerline_points, width=config.TRACK_WIDTH):
        if len(centerline_points) < 3:
            raise ValueError("A track needs at least 3 centerline points to form a closed racing loop.")

        self.points = [(float(pt[0]), float(pt[1])) for pt in centerline_points]
        self.width = float(width)

        self._compute_geometry()

        self.start_position = self.points[0]
        self.start_heading = self._heading_of_segment(0)

        self.finish_line = self._perpendicular_segment(
            self.points[0], self.start_heading, self.width
        )

    def _compute_geometry(self):
        n = len(self.points)
        self.segment_lengths = []
        self.segment_tangents = []
        self.cumulative_lengths = []
        total = 0.0

        for i in range(n):
            a = self.points[i]
            b = self.points[(i + 1) % n]
            length = _distance(a, b)
            self.segment_lengths.append(length)
            self.cumulative_lengths.append(total)

            if length > 0:
                tangent = ((b[0] - a[0]) / length, (b[1] - a[1]) / length)
            else:
                tangent = (1.0, 0.0)
            self.segment_tangents.append(tangent)

            total += length

        self.total_length = total

    def _heading_of_segment(self, index):
        a = self.points[index]
        b = self.points[(index + 1) % len(self.points)]
        return math.atan2(b[1] - a[1], b[0] - a[0])

    def _perpendicular_segment(self, center, heading, length):
        nx = math.cos(heading + math.pi / 2)
        ny = math.sin(heading + math.pi / 2)
        half = length / 2
        p1 = (center[0] - nx * half, center[1] - ny * half)
        p2 = (center[0] + nx * half, center[1] + ny * half)
        return (p1, p2)

    def closest_point_info(self, position):
        best_dist = float("inf")
        best_info = None
        n = len(self.points)

        for i in range(n):
            a = self.points[i]
            b = self.points[(i + 1) % n]
            closest, t, dist = _closest_point_on_segment(position, a, b)

            if dist < best_dist:
                best_dist = dist
                arc_length = self.cumulative_lengths[i] + t * self.segment_lengths[i]
                tangent = self.segment_tangents[i]

                vx = position[0] - closest[0]
                vy = position[1] - closest[1]
                lateral_offset = tangent[0] * vy - tangent[1] * vx

                norm_progress = arc_length / self.total_length if self.total_length > 0 else 0.0

                best_info = {
                    "point": closest,
                    "distance": dist,
                    "segment_index": i,
                    "t": t,
                    "arc_length": arc_length,
                    "progress": norm_progress,
                    "track_direction": tangent,
                    "lateral_offset": lateral_offset
                }

        return best_info

    def distance_from_centerline(self, position):
        return self.closest_point_info(position)["distance"]

    def is_off_track(self, position):
        return self.distance_from_centerline(position) > (self.width / 2)

    def progress(self, position):
        info = self.closest_point_info(position)
        return info["progress"]

    def track_direction(self, position):
        info = self.closest_point_info(position)
        return info["track_direction"]

    def lateral_offset(self, position):
        info = self.closest_point_info(position)
        return info["lateral_offset"]

    def angular_error(self, heading, position):
        direction = self.track_direction(position)
        track_angle = math.atan2(direction[1], direction[0])
        raw_error = heading - track_angle
        normalized_error = (raw_error + math.pi) % (2 * math.pi) - math.pi
        return normalized_error

    def get_boundary_polylines(self):
        n = len(self.points)
        inner = []
        outer = []
        half = self.width / 2

        for i in range(n):
            prev_pt = self.points[i - 1]
            cur_pt = self.points[i]
            next_pt = self.points[(i + 1) % n]

            d1 = math.atan2(cur_pt[1] - prev_pt[1], cur_pt[0] - prev_pt[0])
            d2 = math.atan2(next_pt[1] - cur_pt[1], next_pt[0] - cur_pt[0])
            avg_dir = math.atan2(
                (math.sin(d1) + math.sin(d2)) / 2,
                (math.cos(d1) + math.cos(d2)) / 2
            )

            nx = math.cos(avg_dir + math.pi / 2)
            ny = math.sin(avg_dir + math.pi / 2)

            inner.append((cur_pt[0] - nx * half, cur_pt[1] - ny * half))
            outer.append((cur_pt[0] + nx * half, cur_pt[1] + ny * half))

        return inner, outer


def create_default_track():
    points = [
        (150, 350),
        (150, 200),
        (230, 110),
        (400, 90),
        (560, 90),
        (620, 150),
        (560, 230),
        (460, 250),
        (500, 340),
        (650, 360),
        (800, 300),
        (860, 400),
        (800, 520),
        (620, 560),
        (400, 560),
        (250, 520),
        (170, 450)
    ]
    return Track(points, width=config.TRACK_WIDTH)
