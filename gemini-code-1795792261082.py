import json
import os
import random
import sys
import pygame

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 600
GRID_SIZE = 20
GRID_WIDTH = WIDTH // GRID_SIZE
GRID_HEIGHT = HEIGHT // GRID_SIZE
HIGHSCORE_FILE = "highscore.json"

# Colors
BLACK = (18, 18, 24)
GRID_COLOR = (28, 28, 36)
WHITE = (240, 240, 245)
GREEN = (50, 205, 50)
DARK_GREEN = (34, 139, 34)
RED = (235, 64, 52)
GOLD = (255, 215, 0)
CYAN = (0, 220, 255)
GRAY = (120, 120, 135)

# Directions
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# Setup Display
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Advanced Snake Game")
clock = pygame.time.Clock()

# Fonts
font_small = pygame.font.SysFont("consolas", 20)
font_medium = pygame.font.SysFont("consolas", 32, bold=True)
font_large = pygame.font.SysFont("consolas", 54, bold=True)


def load_high_score():
  if os.path.exists(HIGHSCORE_FILE):
    try:
      with open(HIGHSCORE_FILE, "r") as f:
        return json.load(f).get("high_score", 0)
    except (json.JSONDecodeError, IOError):
      return 0
  return 0


def save_high_score(score):
  with open(HIGHSCORE_FILE, "w") as f:
    json.dump({"high_score": score}, f)


class Particle:

  def __init__(self, x, y, color):
    self.x = x
    self.y = y
    self.color = color
    self.vx = random.uniform(-3, 3)
    self.vy = random.uniform(-3, 3)
    self.life = random.randint(15, 25)

  def update(self):
    self.x += self.vx
    self.y += self.vy
    self.life -= 1

  def draw(self, surface):
    if self.life > 0:
      radius = max(1, self.life // 5)
      pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), radius)


class Snake:

  def __init__(self):
    self.reset()

  def reset(self):
    start_x = GRID_WIDTH // 2
    start_y = GRID_HEIGHT // 2
    self.body = [(start_x, start_y), (start_x - 1, start_y), (start_x - 2, start_y)]
    self.direction = RIGHT
    self.next_direction = RIGHT
    self.grow_pending = 0
    self.slow_timer = 0

  def set_direction(self, new_dir):
    # Prevent 180-degree turns
    if (new_dir[0] * -1, new_dir[1] * -1) != self.direction:
      self.next_direction = new_dir

  def move(self):
    self.direction = self.next_direction
    head_x, head_y = self.body[0]
    dx, dy = self.direction
    new_head = (head_x + dx, head_y + dy)
    self.body.insert(0, new_head)

    if self.grow_pending > 0:
      self.grow_pending -= 1
    else:
      self.body.pop()

    if self.slow_timer > 0:
      self.slow_timer -= 1

  def check_collision(self, obstacles):
    head = self.body[0]
    # Wall collision
    if not (0 <= head[0] < GRID_WIDTH and 0 <= head[1] < GRID_HEIGHT):
      return True
    # Self collision
    if head in self.body[1:]:
      return True
    # Obstacle collision
    if head in obstacles:
      return True
    return False

  def draw(self, surface):
    for i, segment in enumerate(self.body):
      rect = pygame.Rect(
          segment[0] * GRID_SIZE, segment[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE
      )
      color = CYAN if self.slow_timer > 0 else (GREEN if i == 0 else DARK_GREEN)
      pygame.draw.rect(surface, color, rect, border_radius=5)
      pygame.draw.rect(surface, BLACK, rect, 1, border_radius=5)


class Game:

  def __init__(self):
    self.snake = Snake()
    self.high_score = load_high_score()
    self.particles = []
    self.state = "START"  # START, PLAYING, PAUSED, GAMEOVER
    self.reset_game()

  def reset_game(self):
    self.snake.reset()
    self.score = 0
    self.obstacles = []
    self.food = self.spawn_item()
    self.special_food = None
    self.special_type = None
    self.special_timer = 0
    self.particles.clear()

  def spawn_item(self):
    while True:
      pos = (random.randint(0, GRID_WIDTH - 1), random.randint(0, GRID_HEIGHT - 1))
      if (
          pos not in self.snake.body
          and pos not in self.obstacles
          and pos != getattr(self, "food", None)
          and pos != getattr(self, "special_food", None)
      ):
        return pos

  def spawn_particles(self, grid_pos, color):
    px = grid_pos[0] * GRID_SIZE + GRID_SIZE // 2
    py = grid_pos[1] * GRID_SIZE + GRID_SIZE // 2
    for _ in range(15):
      self.particles.append(Particle(px, py, color))

  def add_obstacle(self):
    # Avoid spawning directly in front of snake head
    head_x, head_y = self.snake.body[0]
    dx, dy = self.snake.direction
    danger_zone = {(head_x + dx * i, head_y + dy * i) for i in range(1, 5)}

    for _ in range(50):
      pos = self.spawn_item()
      if pos not in danger_zone:
        self.obstacles.append(pos)
        break

  def update(self):
    if self.state != "PLAYING":
      return

    self.snake.move()

    if self.snake.check_collision(self.obstacles):
      self.spawn_particles(self.snake.body[0], RED)
      if self.score > self.high_score:
        self.high_score = self.score
        save_high_score(self.high_score)
      self.state = "GAMEOVER"
      return

    head = self.snake.body[0]

    # Regular food collision
    if head == self.food:
      self.score += 10
      self.snake.grow_pending += 1
      self.spawn_particles(self.food, RED)
      self.food = self.spawn_item()

      # Add an obstacle every 50 points
      if self.score % 50 == 0:
        self.add_obstacle()

      # 30% chance to spawn special food if none exists
      if self.special_food is None and random.random() < 0.3:
        self.special_food = self.spawn_item()
        self.special_type = random.choice(["GOLD", "SLOW"])
        self.special_timer = 100

    # Special food collision
    if self.special_food and head == self.special_food:
      if self.special_type == "GOLD":
        self.score += 30
        self.snake.grow_pending += 2
        self.spawn_particles(self.special_food, GOLD)
      elif self.special_type == "SLOW":
        self.score += 15
        self.snake.slow_timer = 80
        self.spawn_particles(self.special_food, CYAN)
      self.special_food = None

    # Update special food timer
    if self.special_food:
      self.special_timer -= 1
      if self.special_timer <= 0:
        self.special_food = None

    # Update particles
    for p in self.particles[:]:
      p.update()
      if p.life <= 0:
        self.particles.remove(p)

  def draw_grid(self):
    for x in range(0, WIDTH, GRID_SIZE):
      pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, HEIGHT))
    for y in range(0, HEIGHT, GRID_SIZE):
      pygame.draw.line(screen, GRID_COLOR, (0, y), (WIDTH, y))

  def draw(self):
    screen.fill(BLACK)
    self.draw_grid()

    # Draw obstacles
    for obs in self.obstacles:
      rect = pygame.Rect(obs[0] * GRID_SIZE, obs[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE)
      pygame.draw.rect(screen, GRAY, rect, border_radius=3)

    # Draw food
    food_rect = pygame.Rect(
        self.food[0] * GRID_SIZE, self.food[1] * GRID_SIZE, GRID_SIZE, GRID_SIZE
    )
    pygame.draw.ellipse(screen, RED, food_rect)

    # Draw special food
    if self.special_food:
      color = GOLD if self.special_type == "GOLD" else CYAN
      sp_rect = pygame.Rect(
          self.special_food[0] * GRID_SIZE,
          self.special_food[1] * GRID_SIZE,
          GRID_SIZE,
          GRID_SIZE,
      )
      pygame.draw.ellipse(screen, color, sp_rect)

    # Draw snake & particles
    self.snake.draw(screen)
    for p in self.particles:
      p.draw(screen)

    # HUD
    score_text = font_small.render(
        f"Score: {self.score}   High Score: {self.high_score}", True, WHITE
    )
    screen.blit(score_text, (15, 10))

    # Overlays
    if self.state == "START":
      self.draw_overlay("ADVANCED SNAKE", "Press SPACE to Start")
    elif self.state == "PAUSED":
      self.draw_overlay("PAUSED", "Press P to Resume")
    elif self.state == "GAMEOVER":
      self.draw_overlay(
          "GAME OVER", f"Final Score: {self.score} | Press R to Restart"
      )

    pygame.display.flip()

  def draw_overlay(self, title, subtitle):
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 170))
    screen.blit(overlay, (0, 0))

    title_surf = font_large.render(title, True, GREEN)
    sub_surf = font_medium.render(subtitle, True, WHITE)

    screen.blit(title_surf, title_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40)))
    screen.blit(sub_surf, sub_surf.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 20)))

  def run(self):
    while True:
      for event in pygame.event.get():
        if event.type == pygame.QUIT:
          pygame.quit()
          sys.exit()

        if event.type == pygame.KEYDOWN:
          if self.state == "START" and event.key == pygame.K_SPACE:
            self.state = "PLAYING"
          elif self.state == "GAMEOVER" and event.key == pygame.K_r:
            self.reset_game()
            self.state = "PLAYING"
          elif event.key == pygame.K_p and self.state in ("PLAYING", "PAUSED"):
            self.state = "PAUSED" if self.state == "PLAYING" else "PLAYING"
          elif self.state == "PLAYING":
            if event.key in (pygame.K_UP, pygame.K_w):
              self.snake.set_direction(UP)
            elif event.key in (pygame.K_DOWN, pygame.K_s):
              self.snake.set_direction(DOWN)
            elif event.key in (pygame.K_LEFT, pygame.K_a):
              self.snake.set_direction(LEFT)
            elif event.key in (pygame.K_RIGHT, pygame.K_d):
              self.snake.set_direction(RIGHT)

      self.update()
      self.draw()

      # Dynamic speed scaling
      base_speed = 10 + (self.score // 40)
      current_fps = 7 if self.snake.slow_timer > 0 else min(base_speed, 25)
      clock.tick(current_fps)


if __name__ == "__main__":
  Game().run()