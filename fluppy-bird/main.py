import pygame
import random
import sys

pygame.init()

# --- Constants ---
WIDTH, HEIGHT = 400, 600
FPS = 60
GRAVITY = 0.45
FLAP_STRENGTH = -8
PIPE_SPEED = 3
PIPE_GAP = 150
PIPE_INTERVAL = 1500  # ms

# Colors
SKY_BLUE   = (113, 197, 207)
GROUND_COL = (222, 216, 149)
GREEN      = ( 84, 184,  88)
DARK_GREEN = ( 56, 140,  56)
YELLOW     = (255, 220,  50)
ORANGE     = (255, 160,  30)
WHITE      = (255, 255, 255)
BLACK      = (  0,   0,   0)
RED        = (220,  50,  50)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Fluppy Bird")
clock = pygame.time.Clock()

font_big   = pygame.font.SysFont("Arial", 48, bold=True)
font_med   = pygame.font.SysFont("Arial", 28, bold=True)
font_small = pygame.font.SysFont("Arial", 20)

GROUND_Y = HEIGHT - 80


# --- Drawing helpers ---

def draw_bird(surface, x, y, angle=0):
    """Draw a simple bird shape."""
    bird_surf = pygame.Surface((40, 30), pygame.SRCALPHA)
    # Body
    pygame.draw.ellipse(bird_surf, YELLOW, (0, 5, 34, 22))
    # Wing
    pygame.draw.ellipse(bird_surf, ORANGE, (6, 10, 18, 10))
    # Eye
    pygame.draw.circle(bird_surf, WHITE, (28, 9), 5)
    pygame.draw.circle(bird_surf, BLACK, (30, 9), 3)
    # Beak
    pygame.draw.polygon(bird_surf, ORANGE, [(34, 11), (40, 14), (34, 17)])
    rotated = pygame.transform.rotate(bird_surf, angle)
    rect = rotated.get_rect(center=(x, y))
    surface.blit(rotated, rect)
    return pygame.Rect(x - 14, y - 12, 28, 24)  # collision rect


def draw_pipe(surface, x, top_height, gap):
    pipe_w = 60
    cap_h  = 16
    cap_extra = 6

    # Top pipe
    body_top = pygame.Rect(x, 0, pipe_w, top_height - cap_h)
    cap_top  = pygame.Rect(x - cap_extra, top_height - cap_h, pipe_w + cap_extra * 2, cap_h)
    pygame.draw.rect(surface, GREEN, body_top)
    pygame.draw.rect(surface, DARK_GREEN, body_top, 3)
    pygame.draw.rect(surface, GREEN, cap_top)
    pygame.draw.rect(surface, DARK_GREEN, cap_top, 3)

    # Bottom pipe
    bottom_y = top_height + gap
    body_bot = pygame.Rect(x, bottom_y + cap_h, pipe_w, HEIGHT - bottom_y - cap_h)
    cap_bot  = pygame.Rect(x - cap_extra, bottom_y, pipe_w + cap_extra * 2, cap_h)
    pygame.draw.rect(surface, GREEN, body_bot)
    pygame.draw.rect(surface, DARK_GREEN, body_bot, 3)
    pygame.draw.rect(surface, GREEN, cap_bot)
    pygame.draw.rect(surface, DARK_GREEN, cap_bot, 3)

    top_rect = pygame.Rect(x, 0, pipe_w, top_height)
    bot_rect = pygame.Rect(x, bottom_y, pipe_w, HEIGHT - bottom_y)
    return top_rect, bot_rect


def draw_background(surface):
    surface.fill(SKY_BLUE)
    # Clouds
    for cx, cy in [(60, 80), (200, 50), (330, 110)]:
        pygame.draw.ellipse(surface, WHITE, (cx, cy, 80, 30))
        pygame.draw.ellipse(surface, WHITE, (cx + 20, cy - 15, 50, 30))


def draw_ground(surface):
    pygame.draw.rect(surface, GROUND_COL, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
    pygame.draw.line(surface, (180, 170, 110), (0, GROUND_Y), (WIDTH, GROUND_Y), 3)
    # Grass tufts
    for gx in range(0, WIDTH, 20):
        pygame.draw.line(surface, GREEN, (gx, GROUND_Y), (gx, GROUND_Y - 6), 2)


# --- Game state ---

class Game:
    def __init__(self):
        self.reset()

    def reset(self):
        self.bird_x  = WIDTH // 3
        self.bird_y  = HEIGHT // 2
        self.vel_y   = 0
        self.pipes   = []          # list of [x, top_height, scored]
        self.score   = 0
        self.best    = getattr(self, "best", 0)
        self.alive   = True
        self.started = False
        self.last_pipe_time = pygame.time.get_ticks()

    def flap(self):
        if not self.started:
            self.started = True
        if self.alive:
            self.vel_y = FLAP_STRENGTH

    def update(self):
        if not self.started or not self.alive:
            return

        # Physics
        self.vel_y += GRAVITY
        self.bird_y += self.vel_y
        angle = max(-30, min(30, -self.vel_y * 3))

        # Spawn pipes
        now = pygame.time.get_ticks()
        if now - self.last_pipe_time > PIPE_INTERVAL:
            top_h = random.randint(80, GROUND_Y - PIPE_GAP - 80)
            self.pipes.append([WIDTH + 10, top_h, False])
            self.last_pipe_time = now

        # Move pipes
        for pipe in self.pipes:
            pipe[0] -= PIPE_SPEED

        # Remove off-screen
        self.pipes = [p for p in self.pipes if p[0] > -80]

        # Collision: ground / ceiling
        if self.bird_y >= GROUND_Y - 12 or self.bird_y <= 12:
            self.alive = False

        return angle

    def check_pipe_collision(self, top_rect, bot_rect):
        bird_rect = pygame.Rect(self.bird_x - 14, self.bird_y - 12, 28, 24)
        if bird_rect.colliderect(top_rect) or bird_rect.colliderect(bot_rect):
            self.alive = False

    def check_score(self, pipe):
        if not pipe[2] and pipe[0] + 60 < self.bird_x:
            pipe[2] = True
            self.score += 1
            if self.score > self.best:
                self.best = self.score

    def draw(self, surface):
        draw_background(surface)

        angle = self.update() or 0

        for pipe in self.pipes:
            tr, br = draw_pipe(surface, pipe[0], pipe[1], PIPE_GAP)
            self.check_pipe_collision(tr, br)
            self.check_score(pipe)

        draw_ground(surface)
        draw_bird(surface, self.bird_x, int(self.bird_y), angle)

        # Score
        score_surf = font_big.render(str(self.score), True, WHITE)
        score_shadow = font_big.render(str(self.score), True, BLACK)
        surface.blit(score_shadow, (WIDTH // 2 - score_surf.get_width() // 2 + 2, 32))
        surface.blit(score_surf,   (WIDTH // 2 - score_surf.get_width() // 2,     30))


def draw_start_screen(surface):
    draw_background(surface)
    draw_ground(surface)
    draw_bird(surface, WIDTH // 3, HEIGHT // 2)

    title = font_big.render("Fluppy Bird", True, YELLOW)
    shadow = font_big.render("Fluppy Bird", True, BLACK)
    surface.blit(shadow, (WIDTH // 2 - title.get_width() // 2 + 3, HEIGHT // 3 + 3))
    surface.blit(title,  (WIDTH // 2 - title.get_width() // 2,     HEIGHT // 3))

    hint = font_med.render("Press SPACE or click to flap", True, WHITE)
    surface.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 30))


def draw_game_over(surface, score, best):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 120))
    surface.blit(overlay, (0, 0))

    go_text = font_big.render("Game Over", True, RED)
    surface.blit(go_text, (WIDTH // 2 - go_text.get_width() // 2, HEIGHT // 3 - 20))

    sc_text = font_med.render(f"Score: {score}    Best: {best}", True, WHITE)
    surface.blit(sc_text, (WIDTH // 2 - sc_text.get_width() // 2, HEIGHT // 3 + 55))

    restart = font_small.render("Press SPACE or click to restart", True, WHITE)
    surface.blit(restart, (WIDTH // 2 - restart.get_width() // 2, HEIGHT // 3 + 105))


# --- Main loop ---

def main():
    game = Game()
    state = "start"   # "start" | "play" | "dead"

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            flap_input = (
                event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE
            ) or event.type == pygame.MOUSEBUTTONDOWN

            if flap_input:
                if state == "start":
                    state = "play"
                    game.flap()
                elif state == "play":
                    game.flap()
                elif state == "dead":
                    game.reset()
                    state = "play"
                    game.flap()

        if state == "start":
            draw_start_screen(screen)

        elif state == "play":
            game.draw(screen)
            if not game.alive:
                state = "dead"

        elif state == "dead":
            game.draw(screen)
            draw_game_over(screen, game.score, game.best)

        pygame.display.flip()
        clock.tick(FPS)


if __name__ == "__main__":
    main()
