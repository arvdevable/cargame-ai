# game.py

import math
import pygame
from ai.main import AIController

import car
import config
from car import Car
from track import create_default_track
from controllers import HumanController, FixedPatternController

WHITE = (255, 255, 255)
BLACK = (20, 20, 20)
GRAY = (90, 90, 90)
LIGHT_GRAY = (150, 150, 150)
ROAD_COLOR = (60, 60, 65)
GRASS_COLOR = (34, 90, 44)
FINISH_COLOR = (240, 220, 40)
SENSOR_COLOR = (80, 220, 255)
SENSOR_HIT_COLOR = (255, 90, 90)
HEADING_COLOR = (255, 220, 50)
TRACK_DIR_COLOR = (50, 255, 120)


class CarEntry:
    def __init__(self, car, controller, label):
        self.car = car
        self.controller = controller
        self.label = label


class Game:
    def __init__(self, num_cars=2):
        pygame.init()
        pygame.display.set_caption("Racing AI Sandbox")
        self.screen = pygame.display.set_mode((config.SCREEN_WIDTH, config.SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("consolas", 14)
        if self.font is None:
            self.font = pygame.font.Font(None, 14)

        self.track = create_default_track()
        self.cars = self._create_cars(num_cars)

        self.debug_enabled = True
        self.running = True

    def _create_cars(self, num_cars):
        entries = []

        # car 0 [human]
        player_car = Car(
            *self.track.start_position,
            heading=self.track.start_heading,
            color=(220, 60, 60)
        )
        player_car.update(0.0, self.track)
        entries.append(CarEntry(player_car, HumanController(), "PLAYER"))

        for i in range(1, num_cars):
            ai_car = Car(
                self.track.start_position[0],
                self.track.start_position[1] + 20,
                heading=self.track.start_heading,
                color=(
                    max(0, 60 - (i * 10)),
                    max(0, 120 - i),
                    max(0, 220 - (i * 10)))
            )
            ai_car.update(0.0, self.track)
            entries.append(
                CarEntry(
                    ai_car, AIController(), f"AI {i}"
                )
            )

        self._update_race_positions(entries)
        return entries

    def _update_race_positions(self, entries):
        sorted_entries = sorted(
            entries,
            key=lambda entry: entry.car.continuous_progress,
            reverse=True
        )
        for rank, entry in enumerate(sorted_entries, start=1):
            entry.car.race_position = rank

    def run(self):
        accumulator = 0.0

        while self.running:
            frame_time = self.clock.tick(config.FPS) / 1000.0
            accumulator += frame_time

            self._handle_events()

            while accumulator >= config.FIXED_DT:
                self._tick(config.FIXED_DT)
                accumulator -= config.FIXED_DT

            self._render()

        pygame.quit()

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    self.running = False
                elif event.key == pygame.K_TAB:
                    self.debug_enabled = not self.debug_enabled
                elif event.key == pygame.K_r:
                    self._reset_all_cars()

    def _tick(self, dt):
        for entry in self.cars:
            state = entry.car.get_state()

            try:
                action = entry.controller.get_action(state)
            except TypeError:
                action = entry.controller.get_action()

            entry.car.apply_action(action)
            entry.car.update(dt, self.track)

            if entry.car.collision:
                print("collision detected")
                entry.car.reset(
                    self.track.start_position,
                    self.track.start_heading
                )

        self._update_race_positions(self.cars)

    def _reset_all_cars(self):
        for entry in self.cars:
            entry.car.reset(self.track.start_position, self.track.start_heading)
            entry.car.update(0.0, self.track)
        self._update_race_positions(self.cars)

    def _render(self):
        self.screen.fill(GRASS_COLOR)
        self._draw_track()

        for entry in self.cars:
            self._draw_car(entry.car)
            if self.debug_enabled:
                self._draw_sensors(entry.car)
                self._draw_vectors(entry.car)

        if self.debug_enabled:
            self._draw_debug_text()

        pygame.display.flip()

    def _draw_track(self):
        inner, outer = self.track.get_boundary_polylines()
        pygame.draw.polygon(self.screen, ROAD_COLOR, outer)
        pygame.draw.polygon(self.screen, GRASS_COLOR, inner)

        pygame.draw.polygon(self.screen, LIGHT_GRAY, outer, width=2)
        pygame.draw.polygon(self.screen, LIGHT_GRAY, inner, width=2)

        pts = self.track.points
        for i in range(len(pts)):
            a = pts[i]
            b = pts[(i + 1) % len(pts)]
            pygame.draw.line(self.screen, (200, 200, 120), a, b, 1)

        p1, p2 = self.track.finish_line
        pygame.draw.line(self.screen, FINISH_COLOR, p1, p2, 5)

    def _draw_car(self, car):
        hl = car.length / 2
        hw = car.width / 2
        corners_local = [(hl, 0), (-hl, hw), (-hl * 0.4, 0), (-hl, -hw)]

        cos_h = math.cos(car.heading)
        sin_h = math.sin(car.heading)

        points = []
        for lx, ly in corners_local:
            wx = car.position[0] + lx * cos_h - ly * sin_h
            wy = car.position[1] + lx * sin_h + ly * cos_h
            points.append((wx, wy))

        color = (255, 120, 120) if car.collision else car.color
        pygame.draw.polygon(self.screen, color, points)
        pygame.draw.polygon(self.screen, BLACK, points, width=1)

    def _draw_vectors(self, car):
        heading_len = 30.0
        heading_end = (
            car.position[0] + math.cos(car.heading) * heading_len,
            car.position[1] + math.sin(car.heading) * heading_len
        )
        pygame.draw.line(self.screen, HEADING_COLOR, car.position, heading_end, 2)

        track_dir_len = 25.0
        track_dir_end = (
            car.position[0] + car.track_direction[0] * track_dir_len,
            car.position[1] + car.track_direction[1] * track_dir_len
        )
        pygame.draw.line(self.screen, TRACK_DIR_COLOR, car.position, track_dir_end, 2)

    def _draw_sensors(self, car):
        for reading, hit_point in zip(car.sensor_readings, car.sensor_hit_points):
            color = SENSOR_HIT_COLOR if reading < 1.0 else SENSOR_COLOR
            pygame.draw.line(self.screen, color, car.position, hit_point, 1)
            pygame.draw.circle(self.screen, color, (int(hit_point[0]), int(hit_point[1])), 3)

    def _draw_debug_text(self):
        lines = []
        for entry in self.cars:
            state = entry.car.get_state()
            lines.append(f"[{entry.label}] Rank: {state['race_position']} | Lap: {state['lap']}")
            lines.append(f"  Speed: {state['speed']:.1f} (Signed: {state['signed_speed']:.1f})")
            lines.append(f"  Pos: ({state['position'][0]:.1f}, {state['position'][1]:.1f}) Heading: {state['heading']:.2f} rad")
            lines.append(f"  Progress: {state['progress']:.3f} (Continuous: {state['continuous_progress']:.3f}, Delta: {state['progress_delta']:.4f})")
            lines.append(f"  Track Dir: ({state['track_direction'][0]:.2f}, {state['track_direction'][1]:.2f}) Lat Offset: {state['lateral_offset']:.1f}px")
            lines.append(f"  Angular Error: {state['angular_error']:.2f} rad | Collision: {state['collision']}")
            sensor_str = " ".join(f"{s:.2f}" for s in state["sensors"])
            lines.append(f"  Sensors: [{sensor_str}]")
            lines.append("")

        lines.append("W/S throttle+reverse  A/D steer  SPACE brake")
        lines.append("TAB toggle debug overlay  R reset cars  ESC quit")

        y = 8
        for line in lines:
            surf = self.font.render(line, True, WHITE)
            self.screen.blit(surf, (8, y))
            y += 16
