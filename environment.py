# environment.py

import config
from car import Car
from track import create_default_track


class Environment:
    def __init__(self, render=False):
        self.track = create_default_track()
        self.car = Car(*self.track.start_position, heading=self.track.start_heading)
        self.render_enabled = render
        self._screen = None
        self._clock = None

        if self.render_enabled:
            self._init_render()

    def _init_render(self):
        import pygame

        pygame.init()
        pygame.display.set_caption("Racing AI Environment Sandbox")
        self._screen = pygame.display.set_mode(
            (config.SCREEN_WIDTH, config.SCREEN_HEIGHT)
        )
        self._clock = pygame.time.Clock()

    def reset(self):
        self.car.reset(self.track.start_position, self.track.start_heading)
        self.car.update(0.0, self.track)
        return self.get_state()

    def get_state(self):
        return self.car.get_state()

    def apply_action(self, action):
        self.car.apply_action(action)

    def step(self, dt=config.FIXED_DT):
        self.car.update(dt, self.track)

        if config.AUTO_RESET_ON_COLLISION and self.car.ticks_off_track > config.RESET_AFTER_TICKS:
            self.car.reset(self.track.start_position, self.track.start_heading)
            self.car.update(0.0, self.track)

        if self.render_enabled:
            self._render()

        return self.get_state()

    def get_track_info(self):
        return {
            "points": list(self.track.points),
            "width": self.track.width,
            "total_length": self.track.total_length,
            "start_position": self.track.start_position,
            "start_heading": self.track.start_heading,
            "finish_line": self.track.finish_line
        }

    def _render(self):
        import pygame

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.render_enabled = False
                pygame.quit()
                return

        self._screen.fill((34, 90, 44))
        inner, outer = self.track.get_boundary_polylines()
        pygame.draw.polygon(self._screen, (60, 60, 65), outer)
        pygame.draw.polygon(self._screen, (34, 90, 44), inner)

        p1, p2 = self.track.finish_line
        pygame.draw.line(self._screen, (240, 220, 40), p1, p2, 4)

        for reading, hit_point in zip(self.car.sensor_readings, self.car.sensor_hit_points):
            color = (255, 90, 90) if reading < 1.0 else (80, 220, 255)
            pygame.draw.line(self._screen, color, self.car.position, hit_point, 1)

        pygame.draw.circle(
            self._screen, (220, 60, 60),
            (int(self.car.position[0]), int(self.car.position[1])), 6
        )
        pygame.display.flip()
        self._clock.tick(config.FPS)

    def close(self):
        if self.render_enabled:
            import pygame
            pygame.quit()


if __name__ == "__main__":
    env = Environment(render=False)
    state = env.reset()

    for _ in range(120):
        fake_action = {"throttle": 1.0, "brake": 0.0, "steering": 0.0}
        env.apply_action(fake_action)
        state = env.step()

    print("Smoke test finished. Final state:")
    for key, value in state.items():
        print(f"  {key}: {value}")
