# controllers.py

import pygame


class HumanController:
    def get_action(self):
        keys = pygame.key.get_pressed()

        throttle = 0.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            throttle = 1.0
        elif keys[pygame.K_s] or keys[pygame.K_DOWN]:
            throttle = -1.0

        brake = 1.0 if keys[pygame.K_SPACE] else 0.0

        steering = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            steering = -1.0
        elif keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            steering = 1.0

        return {"throttle": throttle, "brake": brake, "steering": steering}


class FixedPatternController:
    def __init__(self, throttle=0.5, brake=0.0, steering=0.15):
        self.action = {"throttle": throttle, "brake": brake, "steering": steering}

    def get_action(self):
        return dict(self.action)
