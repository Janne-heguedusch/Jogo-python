import random

from pgzero.actor import Actor
from pygame import Rect

WIDTH = 900
HEIGHT = 520
TITLE = "Game (PgZero)"

GRAVITY = 0.55
JUMP_VELOCITY = -12.0
MOVE_SPEED = 4.0

INVINCIBLE_FRAMES = 60
HIT_COOLDOWN_FRAMES = 20

game_state = "menu"  # "menu" | "game" | "game_over"
sound_on = True

lives = 3
score = 0

invincible_timer = 0
hit_cooldown = 0


_bg_sound_name = None


def safe_play_sound(name: str) -> None:
    if not sound_on:
        return
    try:
        s = getattr(sounds, name)
        s.play()
    except Exception:
        pass


def safe_music_play(name: str) -> None:
   
    global _bg_sound_name

    if not sound_on:
        return

  
    safe_music_stop()

  
    try:
        music.play(name)
        music.set_volume(0.6)
        _bg_sound_name = None
        return
    except Exception:
        pass

    
    try:
        s = getattr(sounds, name)
        try:
            s.play(-1)  # loops=-1
        except TypeError:
            s.play()
        _bg_sound_name = name
    except Exception:
        _bg_sound_name = None


def safe_music_stop() -> None:
    global _bg_sound_name
    try:
        music.stop()
    except Exception:
        pass

    if _bg_sound_name:
        try:
            getattr(sounds, _bg_sound_name).stop()
        except Exception:
            pass
        _bg_sound_name = None


class Button:
    def __init__(self, image: str, pos: tuple[int, int], action):
        self.actor = Actor(image, pos)
        self.action = action

    def draw(self) -> None:
        self.actor.draw()

    def collidepoint(self, pos: tuple[int, int]) -> bool:
        return self.actor.collidepoint(pos)

    def click(self) -> None:
        safe_play_sound("click")
        self.action()


FLOOR_Y = 440

platforms = [
    Rect(140, 370, 220, 22),
    Rect(430, 320, 210, 22),
    Rect(690, 380, 160, 22),
]


class AnimatedActor:
    def __init__(self, actor: Actor, idle_frames: list[str], move_frames: list[str]):
        self.actor = actor
        self.idle_frames = idle_frames
        self.move_frames = move_frames
        self.frame_index = 0
        self.frame_tick = 0

    def _animate(self, frames: list[str], speed: int) -> None:
        if not frames:
            return
        self.frame_tick += 1
        if self.frame_tick >= speed:
            self.frame_tick = 0
            self.frame_index = (self.frame_index + 1) % len(frames)
        self.actor.image = frames[self.frame_index]

    def animate_idle(self) -> None:
        self._animate(self.idle_frames, speed=10)

    def animate_move(self) -> None:
        self._animate(self.move_frames, speed=6)


class Hero:
    def __init__(self):
        self.actor = Actor("hero_idle_0", (120, FLOOR_Y - 26))

        self.vx = 0.0
        self.vy = 0.0
        self.on_ground = True

        self.idle_frames = ["hero_idle_0", "hero_idle_1"]
        self.run_frames = ["hero_run_0", "hero_run_1"]
        self.anim = AnimatedActor(self.actor, self.idle_frames, self.run_frames)

        
        self.jump_frames = ["hero_run_0", "hero_run_1"]
        self.jump_frame_index = 0
        self.jump_tick = 0

    def rect(self) -> Rect:
        return Rect(self.actor.x - 20, self.actor.y - 26, 40, 52)

    def _apply_gravity(self) -> None:
        self.vy += GRAVITY
        if self.vy > 14:
            self.vy = 14

    def _collide_floor_and_platforms(self) -> None:
        
        if self.actor.y >= FLOOR_Y - 26:
            self.actor.y = FLOOR_Y - 26
            self.vy = 0
            self.on_ground = True

       
        hero_r = self.rect()
        if self.vy >= 0:
            for plat in platforms:
                if hero_r.colliderect(plat):
                    prev_bottom = (self.actor.y - self.vy) + 26
                    if prev_bottom <= plat.top + 6:
                        self.actor.y = plat.top - 26
                        self.vy = 0
                        self.on_ground = True
                        break

    def _animate_jump(self) -> None:
        self.jump_tick += 1
        if self.jump_tick >= 9:
            self.jump_tick = 0
            self.jump_frame_index = (self.jump_frame_index + 1) % len(self.jump_frames)
        self.actor.image = self.jump_frames[self.jump_frame_index]

    def update(self) -> None:
        
        self.actor.x += self.vx
        self.actor.x = max(20, min(WIDTH - 20, self.actor.x))

        
        self._apply_gravity()
        self.actor.y += self.vy

        
        self.on_ground = False
        self._collide_floor_and_platforms()

        
        if not self.on_ground:
            self._animate_jump()
        elif abs(self.vx) > 0.1:
            self.anim.animate_move()
        else:
            self.anim.animate_idle()

    def move(self, direction: int) -> None:
        self.vx = MOVE_SPEED * direction

    def stop(self) -> None:
        self.vx = 0.0

    def jump(self) -> None:
        if self.on_ground:
            self.vy = JUMP_VELOCITY
            self.on_ground = False
            safe_play_sound("jump")


class Enemy:
    def __init__(self, x: int, y: int, left_limit: int, right_limit: int):
        self.actor = Actor("enemy_idle_0", (x, y))
        self.left_limit = left_limit
        self.right_limit = right_limit

        self.speed = random.choice([-2.2, 2.2])
        self.pause_timer = 0

        # Você tem: enemy_idle_0..3 e enemy_run_0..1 e enemy_walk_2..3
        self.idle_frames = ["enemy_idle_0", "enemy_idle_1", "enemy_idle_2", "enemy_idle_3"]
        self.move_frames = ["enemy_run_0", "enemy_run_1", "enemy_walk_2", "enemy_walk_3"]
        self.anim = AnimatedActor(self.actor, self.idle_frames, self.move_frames)

    def rect(self) -> Rect:
        return Rect(self.actor.x - 20, self.actor.y - 26, 40, 52)

    def update(self) -> None:
        if self.pause_timer > 0:
            self.pause_timer -= 1
            self.anim.animate_idle()
            return

        self.actor.x += self.speed

        if self.actor.x <= self.left_limit:
            self.actor.x = self.left_limit
            self.speed *= -1
            self.pause_timer = 25
        elif self.actor.x >= self.right_limit:
            self.actor.x = self.right_limit
            self.speed *= -1
            self.pause_timer = 25

        self.anim.animate_move()


hero = Hero()
enemies: list[Enemy] = []


def reset_game() -> None:
    global hero, enemies, lives, score, invincible_timer, hit_cooldown

    hero = Hero()
    enemies = [
        Enemy(350, FLOOR_Y - 26, 250, 480),
        Enemy(610, FLOOR_Y - 26, 540, 860),
        Enemy(520, 294, 440, 640),  # plataforma do meio
    ]

    lives = 3
    score = 0
    invincible_timer = 0
    hit_cooldown = 0


def start_game() -> None:
    global game_state
    reset_game()
    game_state = "game"
    safe_music_play("bg_music")


def toggle_sound() -> None:
    global sound_on
    sound_on = not sound_on
    if not sound_on:
        safe_music_stop()
    elif game_state == "game":
        safe_music_play("bg_music")


def quit_game() -> None:
    raise SystemExit


start_button = Button("button_start", (WIDTH // 2, 200), start_game)
sound_button = Button("button_sound", (WIDTH // 2, 280), toggle_sound)
exit_button = Button("button_exit", (WIDTH // 2, 360), quit_game)

retry_button = Button("button_start", (WIDTH // 2, HEIGHT // 2 + 90), start_game)


def on_mouse_down(pos):
    global game_state

    if game_state == "menu":
        if start_button.collidepoint(pos):
            start_button.click()
        elif sound_button.collidepoint(pos):
            sound_button.click()
        elif exit_button.collidepoint(pos):
            exit_button.click()
        return

    if game_state == "game_over":
        if retry_button.collidepoint(pos):
            retry_button.click()


def on_key_down(key):
    global game_state

    if game_state == "game":
        if key == keys.SPACE:
            hero.jump()
        return

    if game_state == "game_over":
        if key == keys.RETURN:
            start_game()
        elif key == keys.ESCAPE:
            game_state = "menu"


def update():
    global invincible_timer, hit_cooldown, lives, score, game_state

    if game_state != "game":
        return

   
    if keyboard.left:
        hero.move(-1)
    elif keyboard.right:
        hero.move(1)
    else:
        hero.stop()

    
    if invincible_timer > 0:
        invincible_timer -= 1
    if hit_cooldown > 0:
        hit_cooldown -= 1

    hero.update()
    for enemy in enemies:
        enemy.update()

    
    if invincible_timer == 0 and hit_cooldown == 0:
        hero_r = hero.rect()
        for enemy in enemies:
            if hero_r.colliderect(enemy.rect()):
                lives -= 1
                invincible_timer = INVINCIBLE_FRAMES
                hit_cooldown = HIT_COOLDOWN_FRAMES
                safe_play_sound("hit")
                break

    
    score += 1

    if lives <= 0:
        game_state = "game_over"
        safe_music_stop()


def draw_platforms():
    for plat in platforms:
        screen.draw.filled_rect(plat, (60, 60, 60))


def draw_hud():
    screen.draw.text(f"Lives: {lives}", (12, 10), fontsize=34, color="white")
    screen.draw.text(f"Score: {score // 10}", (12, 46), fontsize=30, color="white")
    if invincible_timer > 0:
        screen.draw.text("INVINCIBLE", (12, 78), fontsize=24, color="yellow")


def draw():
    screen.clear()
    screen.fill((30, 30, 40))

    if game_state == "menu":
        screen.draw.text("MAIN MENU", center=(WIDTH // 2, 110), fontsize=64, color="white")
        start_button.draw()
        sound_button.draw()
        exit_button.draw()

        status = "ON" if sound_on else "OFF"
        screen.draw.text(f"Sound: {status}", center=(WIDTH // 2, 430), fontsize=34, color="white")
        screen.draw.text("Arrows: move   SPACE: jump", center=(WIDTH // 2, 470), fontsize=28, color="white")
        return

    draw_platforms()
    screen.draw.filled_rect(Rect(0, FLOOR_Y, WIDTH, HEIGHT - FLOOR_Y), (40, 45, 50))

    hero.actor.draw()
    for enemy in enemies:
        enemy.actor.draw()

    draw_hud()

    if game_state == "game_over":
        screen.draw.text("GAME OVER", center=(WIDTH // 2, HEIGHT // 2 - 40), fontsize=80, color="red")
        screen.draw.text(
            "Press ENTER to restart  |  ESC to menu",
            center=(WIDTH // 2, HEIGHT // 2 + 20),
            fontsize=34,
            color="white",
        )
        retry_button.draw()
