# fighting_maxed_menu_and_char_final_fix_complete.py
import pygame
import sys
import math
import time
import random
from typing import Optional, List, Dict, Any

pygame.init()

# --- Window and Constants ---
WIDTH, HEIGHT = 900, 500
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("1v1 Anime Fighting Game — Maxed")
clock = pygame.time.Clock()
FPS = 60

# --- Colors ---
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 50, 50)
BLUE = (50, 50, 220)
YELLOW = (240, 240, 70)
GREEN = (50, 220, 50)
GREY = (200, 200, 200)
LIGHT_GREY = (230, 230, 230)
SKY = (140, 190, 255)
MOUNTAIN = (100, 90, 140)
SILHOUETTE = (30, 30, 40)
DARK_RED = (150, 0, 0)
DARK_BLUE = (0, 0, 150)

# --- Game States ---
MENU = 0
PLAYING = 1
GAME_OVER = 2
GAME_STATE = MENU

# --- Game Variables ---
player1: Optional['Player'] = None
player2: Optional['Player'] = None
selected_difficulty = "EASY"
selected_p1_char = "GOKU"
selected_p2_char = "PICCOLO"
winner_text = ""
clashes = []
shake_timer = 0.0
shake_strength = 0.0

# --- Gameplay constants (Base Values) ---
PLAYER_WIDTH, PLAYER_HEIGHT = 48, 96
GROUND_Y = HEIGHT - 50
GRAVITY = 0.9
JUMP_SPEED = -14
MOVE_ACCEL = 1.2
MAX_MOVE_SPEED = 6.0
FRICTION = 0.85
ATTACK_COOLDOWN = 18
KI_COOLDOWN = 90
KNOCKBACK_FORCE = 10
STUN_DURATION = 0.28
HIT_INVULN_TIME = 0.6
HP_REGEN_RATE = 3.0
DASH_SPEED = 14.0
DASH_TIME = 0.12
DASH_COOLDOWN = 0.6
CHARGE_RATE = 22.0
MAX_CHARGE = 100.0
TRANSFORM_THRESHOLD = 80.0
TRANSFORM_DURATION = 6.0

# FIX: Set Frame W/H based on PICCOLO's small size, scale up to desired 48x96
FRAME_W = 19
FRAME_H = 32
SCALE = 3.0 # Scaling 19x32 up by 3.0 yields the desired size (~57x96)

# --- Menu Constants (GLOBAL FIX for UnboundLocalError) ---
W_BTN = 100
H_BTN = 40
X_BASE_P1 = WIDTH // 4 - 150
Y_BASE_P1 = 150
X_BASE_P2 = WIDTH * 3 // 4 - 150
Y_BASE_P2 = 150
X_DIFF_BASE = WIDTH // 2 - (W_BTN * 3 + 20) // 2
Y_DIFF_BASE = HEIGHT // 2 + 50


# --- Character Definitions ---
CHARACTERS: Dict[str, Dict[str, Any]] = {
    "GOKU": {"color": RED, "max_health": 120, "melee_damage": 12, "ki_damage": 6, "move_speed": 6.0, "ki_cooldown_mult": 1.0, "sprite_path": "goku_sprites.png"},
    "GOHAN": {"color": YELLOW, "max_health": 100, "melee_damage": 15, "ki_damage": 5, "move_speed": 6.8, "ki_cooldown_mult": 1.1, "sprite_path": "gohan_sprites.png"},
    "PICCOLO": {"color": GREEN, "max_health": 130, "melee_damage": 8, "ki_damage": 9, "move_speed": 5.4, "ki_cooldown_mult": 0.8, "sprite_path": "piccolo_sprites.png"}
}

# --- Background loading (Robust check) ---
# FIX: Changed path to match uploaded file name (background.jpg)
BACKGROUND_IMAGE_PATH = "background.jpg" 
background_image: Optional[pygame.Surface] = None
try:
    temp_img = pygame.image.load(BACKGROUND_IMAGE_PATH).convert()
    background_image = pygame.transform.scale(temp_img, (WIDTH, HEIGHT))
except Exception:
    background_image = None

# --- Utilities and Font ---
def _lerp(a, b, t):
    return a + (b - a) * t
font_large = pygame.font.Font(None, 48)
font_medium = pygame.font.Font(None, 32)
font_small = pygame.font.Font(None, 24)

# --- Button Class ---
class Button:
    def __init__(self, x, y, width, height, text, action=None, color=GREY, text_color=BLACK):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.action = action
        self.color = color
        self.text_color = text_color
        self.is_hovered = False

    def draw(self, surface):
        draw_color = self.color
        if self.is_hovered:
            draw_color = (min(255, self.color[0]+30), min(255, self.color[1]+30), min(255, self.color[2]+30))
        
        pygame.draw.rect(surface, draw_color, self.rect, border_radius=8)
        pygame.draw.rect(surface, BLACK, self.rect, 3, border_radius=8)
        
        text_surf = font_medium.render(self.text, True, self.text_color)
        text_rect = text_surf.get_rect(center=self.rect.center)
        surface.blit(text_surf, text_rect)

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.is_hovered = self.rect.collidepoint(event.pos)
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.is_hovered and self.action:
                self.action()
                return True
        return False

# --- SpriteSheet & Animation (Fixed Robust Loading) ---
class SpriteSheet:
    def __init__(self, filename: str):
        self.sheet: Optional[pygame.Surface] = None
        self.loaded = False
        try:
            self.sheet = pygame.image.load(filename).convert_alpha()
            self.loaded = True
        except pygame.error:
            self.loaded = False
            
    def get_image(self, x:int, y:int, w:int, h:int, scale:float=1.0, flip:bool=False) -> pygame.Surface:
        if not self.loaded or not self.sheet:
            return pygame.Surface((int(w*scale), int(h*scale)), pygame.SRCALPHA)
            
        image = pygame.Surface((w, h), pygame.SRCALPHA).convert_alpha()
        image.blit(self.sheet, (0,0), (x, y, w, h))
        # Set magenta pixels to transparent (common for imported sprites)
        image.set_colorkey((255, 0, 255)) 

        if scale != 1.0:
            image = pygame.transform.scale(image, (int(w*scale), int(h*scale)))
        if flip:
            image = pygame.transform.flip(image, True, False)
        return image
    
class NullAnimation:
    """Placeholder animation object for when sprites fail to load."""
    def __init__(self):
        # Fallback size for missing sprites to match target player dimensions
        self.frames = [pygame.Surface((PLAYER_WIDTH, PLAYER_HEIGHT), pygame.SRCALPHA)]
        self.frames[0].fill((255, 0, 255)) # Magenta for visibility
        self.done = True
    def update(self): pass
    def get_frame(self) -> pygame.Surface: return self.frames[0]
    def reset(self): self.done = True

class Animation(NullAnimation):
    def __init__(self, frames: List[pygame.Surface], speed:int, loop:bool=True):
        
        # Ensure frames are not empty (check for zero size surfaces if loading failed silently)
        valid_frames = [f for f in frames if f.get_size() != (0, 0)]
        if not valid_frames:
            super().__init__()
            return

        self.frames = valid_frames
        self.speed = max(1, int(speed))
        self.loop = loop
        self.index = 0
        self.timer = 0
        self.done = False

    def update(self):
        if self.done and not self.loop: return
        self.timer += 1
        if self.timer >= self.speed:
            self.timer = 0
            if self.loop:
                self.index = (self.index + 1) % len(self.frames)
            else:
                if self.index < len(self.frames) - 1:
                    self.index += 1
                else: self.done = True

    def get_frame(self) -> pygame.Surface: return self.frames[self.index]
    def reset(self): self.index = 0; self.timer = 0; self.done = False

# --- Ki Blast ---
class KiBlast(pygame.sprite.Sprite):
    def __init__(self, owner, x:int, y:int, direction:int, color, damage:int=6, charge:float=0.0):
        super().__init__()
        self.owner = owner
        self.direction = int(math.copysign(1, direction))
        self.color = color
        self.base_speed = 12 + (charge / 12.0)
        self.speed = self.base_speed * self.direction
        self.damage = int(damage * (1 + charge/60.0))
        self.charge = charge
        self.length = int(140 + charge)
        self.height = int(28 + (charge / 6.0))
        self.image = pygame.Surface((self.length, self.height), pygame.SRCALPHA)
        self.rect = self.image.get_rect(center=(x, y))
        self.timer = 0
        self.particles = []

    def _spawn_particle(self):
        self.particles.append({"x": random.uniform(-20, 10), "y": random.uniform(-self.height/2, self.height/2), "vx": random.uniform(-1.0, 1.0), "vy": random.uniform(-0.6, 0.6), "life": random.uniform(0.3, 0.9), "t": 0.0, "r": random.uniform(1.5, 5.0)})

    def update(self):
        self.rect.x += int(self.speed)
        self.timer += 1
        if random.random() < 0.45: self._spawn_particle()
        newp = []
        for p in self.particles:
            p["t"] += 1.0 / FPS
            p["x"] += p["vx"]; p["y"] += p["vy"]
            p["r"] *= 0.995
            if p["t"] < p["life"] and p["r"] > 0.4: newp.append(p)
        self.particles = newp

        surf = pygame.Surface((self.length, self.height), pygame.SRCALPHA)
        for i, (mul, a) in enumerate(((1.9, 48), (1.3, 120))):
            r = int(self.length * 0.5 * mul)
            h = int(self.height * mul)
            rect = pygame.Rect(int(self.length*0.08), (self.height-h)//2, r, h)
            glow = (*self.color[:3], int(a * (1.0 - i*0.25)))
            pygame.draw.ellipse(surf, glow, rect)
        core = pygame.Rect(int(self.length*0.28), self.height//2 - 8, int(self.length*0.44), 16)
        pygame.draw.ellipse(surf, (255, 250, 210, 255), core)
        for p in self.particles:
            lifef = 1.0 - (p["t"]/p["life"])
            px = int(self.length//2 + p["x"])
            py = int(self.height//2 + p["y"])
            col = (255, 230, 170, int(220 * lifef))
            pygame.draw.circle(surf, col, (px, py), max(1, int(p["r"])))
        if self.direction < 0:
            surf = pygame.transform.flip(surf, True, False)
        self.image = surf
        center = self.rect.center
        self.rect = self.image.get_rect(center=center)

        if self.rect.right < -50 or self.rect.left > WIDTH + 50: self.kill()

# --- Player class ---
class Player:
    def __init__(self, x:int, char_key:str, controls:dict, name:str="Fighter", ai:bool=False):
        
        char_data = CHARACTERS.get(char_key, CHARACTERS["GOKU"]) 
        
        self.name = name
        self.char_key = char_key
        self.color = char_data["color"]
        self.controls = controls
        self.pos = pygame.math.Vector2(x, GROUND_Y - PLAYER_HEIGHT)
        self.vel = pygame.math.Vector2(0, 0)
        self.on_ground = True

        # Combat Stats 
        self.max_hp = char_data["max_health"]
        self.melee_damage = char_data["melee_damage"]
        self.ki_damage = char_data["ki_damage"]
        self.max_move_speed = char_data["move_speed"]
        self.ki_cooldown = int(KI_COOLDOWN * char_data["ki_cooldown_mult"])
        self.hp = self.max_hp
        self.attack_timer = 0
        self.ki_timer = 0
        self.attacking = False
        self.attack_rect = pygame.Rect(0,0,24,24)
        self.blocking = False
        self.stun_timer = 0.0
        self.invuln_timer = 0.0
        self.last_hit_time = 0.0
        self.knockback_vel = 0.0
        self.dash_timer = 0.0
        self.dash_cooldown = 0.0
        self.dashing = False
        self.charge = 0.0
        self.transformed = False
        self.transform_timer = 0.0
        self.last_left_t = 0.0
        self.last_right_t = 0.0
        self.is_ai = ai

        # Animation setup
        self.use_spritesheet = False
        self.animations: Dict[str, Animation] = {}
        self.state = "idle"
        self.facing = 1
        self.draw_image: Optional[pygame.Surface] = None
        
        sprite_sheet_path = char_data["sprite_path"]
        
        if sprite_sheet_path:
            ss = SpriteSheet(sprite_sheet_path)
            
            if ss.loaded: 
                try:
                    # Determine frame size for cropping. We will scale all to match the target size (48x96).
                    # Piccolo frames are ~19x32 and need SCALE=3.0 to reach ~57x96 (close enough).
                    # Goku/Gohan frames are larger, around 24x48. We will use a dedicated size for them.
                    
                    if char_key == "PICCOLO":
                        # FIX: Use Piccolo's actual sprite size (~19x32) and the global SCALE (3.0)
                        piccolo_w, piccolo_h = 19, 32 
                        
                        # Piccolo Sprites - based on piccolo_sprites.png 
                        # Row 2 (index 1) is idle/run, Row 3 (index 2) is attack frames
                        idle_frames = [
                            ss.get_image(0, piccolo_h * 1, piccolo_w, piccolo_h, scale=SCALE), 
                            ss.get_image(piccolo_w * 1, piccolo_h * 1, piccolo_w, piccolo_h, scale=SCALE)
                        ] 
                        run_frames = [
                            ss.get_image(piccolo_w * 2, piccolo_h * 1, piccolo_w, piccolo_h, scale=SCALE), 
                            ss.get_image(piccolo_w * 3, piccolo_h * 1, piccolo_w, piccolo_h, scale=SCALE), 
                            ss.get_image(piccolo_w * 4, piccolo_h * 1, piccolo_w, piccolo_h, scale=SCALE)
                        ]
                        attack_frames = [
                            ss.get_image(piccolo_w * 0, piccolo_h * 2, piccolo_w, piccolo_h, scale=SCALE), 
                            ss.get_image(piccolo_w * 1, piccolo_h * 2, piccolo_w, piccolo_h, scale=SCALE) 
                        ]
                        jump_frame = [ss.get_image(piccolo_w * 0, piccolo_h * 3, piccolo_w, piccolo_h, scale=SCALE)]
                        hurt_frame = [ss.get_image(piccolo_w * 5, piccolo_h * 2, piccolo_w, piccolo_h, scale=SCALE)]
                        block_frame = [ss.get_image(piccolo_w * 0, piccolo_h * 4, piccolo_w, piccolo_h, scale=SCALE)] # Guess
                        
                    elif char_key == "GOKU":
                        # FIX: Use Goku's actual sprite size (~24x48) and the scale needed to hit 96 height (SCALE=2.0)
                        goku_w, goku_h = 24, 48
                        goku_scale = 2.0
                        
                        # Goku Sprites (Assuming a standard 6 frames per row layout based on the sheet image)
                        idle_frames = [
                            ss.get_image(0, goku_h * 0, goku_w, goku_h, scale=goku_scale), 
                            ss.get_image(goku_w * 1, goku_h * 0, goku_w, goku_h, scale=goku_scale)
                        ]
                        run_frames = [
                            ss.get_image(goku_w * 0, goku_h * 1, goku_w, goku_h, scale=goku_scale), 
                            ss.get_image(goku_w * 1, goku_h * 1, goku_w, goku_h, scale=goku_scale), 
                            ss.get_image(goku_w * 2, goku_h * 1, goku_w, goku_h, scale=goku_scale)
                        ]
                        attack_frames = [
                            ss.get_image(goku_w * 0, goku_h * 2, goku_w, goku_h, scale=goku_scale), 
                            ss.get_image(goku_w * 1, goku_h * 2, goku_w, goku_h, scale=goku_scale)
                        ]
                        jump_frame = [ss.get_image(goku_w * 0, goku_h * 3, goku_w, goku_h, scale=goku_scale)]
                        hurt_frame = [ss.get_image(goku_w * 5, goku_h * 2, goku_w, goku_h, scale=goku_scale)]
                        block_frame = [ss.get_image(goku_w * 0, goku_h * 4, goku_w, goku_h, scale=goku_scale)] # Guess
                        
                    elif char_key == "GOHAN":
                         # FIX: Use Gohan's estimated sprite size (~24x48) and the scale needed to hit 96 height (SCALE=2.0)
                        gohan_w, gohan_h = 24, 48
                        gohan_scale = 2.0
                        
                         # Gohan Sprites (Similar assumptions for frames, adapting to the sheet layout)
                        idle_frames = [
                            ss.get_image(0, gohan_h * 0, gohan_w, gohan_h, scale=gohan_scale), 
                            ss.get_image(gohan_w * 1, gohan_h * 0, gohan_w, gohan_h, scale=gohan_scale)
                        ]
                        run_frames = [
                            ss.get_image(gohan_w * 0, gohan_h * 2, gohan_w, gohan_h, scale=gohan_scale), 
                            ss.get_image(gohan_w * 1, gohan_h * 2, gohan_w, gohan_h, scale=gohan_scale), 
                            ss.get_image(gohan_w * 2, gohan_h * 2, gohan_w, gohan_h, scale=gohan_scale)
                        ]
                        attack_frames = [
                            ss.get_image(gohan_w * 5, gohan_h * 3, gohan_w, gohan_h, scale=gohan_scale), 
                            ss.get_image(gohan_w * 6, gohan_h * 3, gohan_w, gohan_h, scale=gohan_scale) 
                        ]
                        jump_frame = [ss.get_image(gohan_w * 10, gohan_h * 1, gohan_w, gohan_h, scale=gohan_scale)]
                        hurt_frame = [ss.get_image(gohan_w * 1, gohan_h * 4, gohan_w, gohan_h, scale=gohan_scale)]
                        block_frame = [ss.get_image(gohan_w * 0, gohan_h * 1, gohan_w, gohan_h, scale=gohan_scale)]
                        
                    else:
                        # Fallback to Goku frames/size
                        goku_w, goku_h = 24, 48
                        goku_scale = 2.0
                        idle_frames = [ss.get_image(0, goku_h * 0, goku_w, goku_h, scale=goku_scale), ss.get_image(goku_w * 1, goku_h * 0, goku_w, goku_h, scale=goku_scale)]
                        run_frames = [ss.get_image(goku_w * 0, goku_h * 1, goku_w, goku_h, scale=goku_scale), ss.get_image(goku_w * 1, goku_h * 1, goku_w, goku_h, scale=goku_scale), ss.get_image(goku_w * 2, goku_h * 1, goku_w, goku_h, scale=goku_scale)]
                        attack_frames = [ss.get_image(goku_w * 0, goku_h * 2, goku_w, goku_h, scale=goku_scale), ss.get_image(goku_w * 1, goku_h * 2, goku_w, goku_h, scale=goku_scale)]
                        jump_frame = [ss.get_image(goku_w * 0, goku_h * 3, goku_w, goku_h, scale=goku_scale)]
                        hurt_frame = [ss.get_image(goku_w * 5, goku_h * 2, goku_w, goku_h, scale=goku_scale)]
                        block_frame = [ss.get_image(goku_w * 0, goku_h * 4, goku_w, goku_h, scale=goku_scale)]


                    self.animations['idle'] = Animation(idle_frames, speed=10, loop=True)
                    self.animations['run'] = Animation(run_frames, speed=6, loop=True)
                    self.animations['attack'] = Animation(attack_frames, speed=6, loop=False)
                    self.animations['jump'] = Animation(jump_frame, speed=12, loop=False)
                    self.animations['hurt'] = Animation(hurt_frame, speed=12, loop=False)
                    self.animations['block'] = Animation(block_frame, speed=12, loop=True)
                    self.use_spritesheet = True
                except Exception:
                    self.use_spritesheet = False
            
        # Initialize current_animation and rect safely
        if self.use_spritesheet and self.animations:
            self.current_animation = self.animations.get('idle', NullAnimation())
            self.image = self.current_animation.get_frame()
            # The rect size should be based on the final scaled image size (which is close to 48x96)
            self.rect = pygame.Rect(x, GROUND_Y-PLAYER_HEIGHT, self.image.get_width(), self.image.get_height())
            self.rect.midbottom = (x + PLAYER_WIDTH//2, GROUND_Y)
        else:
            self.current_animation = NullAnimation()
            self.image = None
            self.rect = pygame.Rect(x, GROUND_Y-PLAYER_HEIGHT, PLAYER_WIDTH, PLAYER_HEIGHT)
        
        self.ki_group = pygame.sprite.Group()

    # Set state and select animation
    def set_state(self, new_state:str):
        if new_state == self.state: return
            
        if self.state in ('attack', 'hurt') and not self.current_animation.done: return
            
        self.state = new_state
        if self.use_spritesheet and new_state in self.animations:
            self.current_animation = self.animations[new_state]
            self.current_animation.reset()
        elif not self.use_spritesheet:
            self.current_animation.reset() 

    # Input handling
    def handle_input(self, keys):
        if self.stun_timer > 0: self.set_state('hurt'); return
        
        if self.state == 'attack' and not self.current_animation.done:
            self.blocking = False
            return
            
        self.blocking = False
        left_key = self.controls.get('left'); right_key = self.controls.get('right'); jump_key = self.controls.get('jump')
        attack_key = self.controls.get('attack'); ki_key = self.controls.get('ki'); block_key = self.controls.get('block')
        dash_key = self.controls.get('dash'); charge_key = self.controls.get('charge')

        horiz = 0.0
        if left_key is not None and keys[left_key]: horiz -= 1.0; self.facing = -1
        if right_key is not None and keys[right_key]: horiz += 1.0; self.facing = 1

        self.vel.x += horiz * MOVE_ACCEL
        if not self.dashing: self.vel.x = max(-self.max_move_speed, min(self.max_move_speed, self.vel.x))

        if jump_key is not None and keys[jump_key] and self.on_ground: self.vel.y = JUMP_SPEED; self.on_ground = False

        now = time.time()
        if dash_key is not None and keys[dash_key] and self.dash_cooldown <= 0 and not self.dashing:
            self.dashing = True; self.dash_timer = DASH_TIME; self.dash_cooldown = DASH_COOLDOWN; self.vel.x = DASH_SPEED * self.facing

        if attack_key is not None and keys[attack_key] and self.attack_timer <= 0:
            self.attacking = True; self.attack_timer = ATTACK_COOLDOWN
            if self.facing == 1: self.attack_rect = pygame.Rect(self.rect.right, self.rect.top + int(self.rect.height * 0.28), 44, 30)
            else: self.attack_rect = pygame.Rect(self.rect.left - 44, self.rect.top + int(self.rect.height * 0.28), 44, 30)
            self.set_state('attack'); return

        if ki_key is not None and keys[ki_key] and self.ki_timer <= 0:
            if self.charge > 6.0:
                bx = self.rect.centerx + (36 * self.facing); by = self.rect.centery - 6
                charge_amount = min(self.charge, MAX_CHARGE)
                self.spawn_ki(bx, by, self.facing, charge=charge_amount); self.charge = 0.0; self.ki_timer = self.ki_cooldown
            else:
                bx = self.rect.centerx + (26 * self.facing); by = self.rect.centery - 8
                self.spawn_ki(bx, by, self.facing, charge=0.0); self.ki_timer = int(self.ki_cooldown * 0.85)

        if block_key is not None and keys[block_key]: self.blocking = True; self.set_state('block')
        if charge_key is not None and keys[charge_key]:
            self.charge = min(MAX_CHARGE, self.charge + CHARGE_RATE * (1.0 / FPS))
            self.vel.x *= 0.92
            if self.charge >= TRANSFORM_THRESHOLD and not self.transformed:
                self.transformed = True; self.transform_timer = TRANSFORM_DURATION
                
        if self.state == 'hurt':
            if self.current_animation.done: self.set_state('idle')
        elif self.state == 'attack':
            if self.current_animation.done: self.set_state('idle')
        elif self.stun_timer <= 0:
            if not self.on_ground: self.set_state('jump')
            else:
                if self.blocking: self.set_state('block')
                elif self.dashing or abs(self.vel.x) > 0.8: self.set_state('run')
                else: self.set_state('idle')

    def spawn_ki(self, x, y, dir, charge:float=0.0):
        color = (240, 230, 140) if charge > 0.0 else YELLOW
        kb = KiBlast(self, x, y, dir, color, damage=self.ki_damage, charge=charge)
        self.ki_group.add(kb)

    def apply_physics(self, dt):
        self.vel.y += GRAVITY * (1.0 if not self.transformed else 0.86)
        self.pos += self.vel
        if self.dashing: self.dash_timer -= dt;
        if self.dash_timer <= 0: self.dashing = False
        if self.dash_cooldown > 0: self.dash_cooldown = max(0.0, self.dash_cooldown - dt)

        if self.on_ground and not self.dashing:
            self.vel.x *= FRICTION
            if abs(self.vel.x) < 0.12: self.vel.x = 0.0

        if self.pos.y + PLAYER_HEIGHT >= GROUND_Y:
            self.pos.y = GROUND_Y - PLAYER_HEIGHT; self.vel.y = 0; self.on_ground = True
        else: self.on_ground = False

        self.pos.x = max(6, min(WIDTH - PLAYER_WIDTH - 6, self.pos.x))
        self.rect.topleft = (int(self.pos.x), int(self.pos.y))

    def take_damage(self, amount:int, source_dir:int, knockback_force:float=KNOCKBACK_FORCE):
        now = time.time()
        if self.invuln_timer > 0: return False
        
        if self.blocking: amount = int(amount * 0.2); knockback_force *= 0.25; self.stun_timer = 0.05
        
        self.hp = max(0, self.hp - amount)
        self.last_hit_time = now
        self.invuln_timer = HIT_INVULN_TIME
        if not self.blocking: self.stun_timer = STUN_DURATION
        
        self.knockback_vel = knockback_force * (-source_dir)
        self.set_state('hurt'); return True

    def update(self, dt):
        global GAME_STATE, winner_text
        if self.attack_timer > 0: self.attack_timer -= 1
        else: self.attacking = False
        if self.ki_timer > 0: self.ki_timer -= 1
        if self.stun_timer > 0: self.stun_timer = max(0.0, self.stun_timer - dt)
        if self.invuln_timer > 0: self.invuln_timer = max(0.0, self.invuln_timer - dt)
        if self.transformed:
            self.transform_timer -= dt
            if self.transform_timer <= 0: self.transformed = False; self.charge = 0.0
        if (time.time() - self.last_hit_time) > 2.0 and self.hp < self.max_hp:
            self.hp = min(self.max_hp, self.hp + HP_REGEN_RATE * dt)

        self.ki_group.update()
        self.apply_physics(dt)
        
        self.vel.x += self.knockback_vel
        self.knockback_vel *= 0.85

        self.current_animation.update()
        if self.use_spritesheet:
            self.image = self.current_animation.get_frame()
            if self.facing < 0: self.draw_image = pygame.transform.flip(self.image, True, False)
            else: self.draw_image = self.image
            # Update rect position, maintaining the bottom alignment
            old_midbottom = self.rect.midbottom
            self.rect = self.draw_image.get_rect(topleft=(int(self.pos.x), int(self.pos.y)))
            self.rect.midbottom = old_midbottom
            self.pos.y = self.rect.top # Keep pos and rect in sync
            self.pos.x = self.rect.left
        else:
            self.draw_image = None
            
        if self.hp <= 0 and GAME_STATE == PLAYING:
            winner_text = f"{player2.name if self is player1 else player1.name} Wins!"
            GAME_STATE = GAME_OVER


    def draw(self, surface):
        if self.transformed:
            aura_scale = 1.0 + 0.05 * math.sin(time.time() * 12)
            w = int((self.rect.width+28) * aura_scale); h = int((self.rect.height+28) * aura_scale)
            aura_surf = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(aura_surf, (255, 200, 80, 80), aura_surf.get_rect(), special_flags=pygame.BLEND_ADD)
            surface.blit(aura_surf, (self.rect.centerx - w//2, self.rect.centery - h//2))
        elif self.charge > 4.0:
            aura_surf = pygame.Surface((self.rect.width+24, self.rect.height+24), pygame.SRCALPHA)
            alpha = int(30 + min(180, (self.charge / MAX_CHARGE) * 220))
            pygame.draw.ellipse(aura_surf, (240, 220, 140, alpha), aura_surf.get_rect())
            surface.blit(aura_surf, (self.rect.x - 12, self.rect.y - 12), special_flags=pygame.BLEND_ADD)

        if self.draw_image is not None:
            if self.invuln_timer > 0 and int(self.invuln_timer * 10) % 2 == 0:
                flash_surf = pygame.Surface((self.rect.width, self.rect.height), pygame.SRCALPHA)
                flash_surf.fill((255, 255, 255, 120))
                surface.blit(self.draw_image, (self.rect.x, self.rect.y))
                surface.blit(flash_surf, (self.rect.x, self.rect.y), special_flags=pygame.BLEND_ADD)
            else:
                surface.blit(self.draw_image, (self.rect.x, self.rect.y))
        else:
            # Fallback drawing (colored rectangle)
            base = pygame.Rect(self.rect.x, self.rect.y, PLAYER_WIDTH, PLAYER_HEIGHT)
            pygame.draw.rect(surface, self.color, base)
            pygame.draw.rect(surface, BLACK, base, 2)
            pygame.draw.circle(surface, BLACK, (self.rect.centerx, self.rect.y + 18), 10)
            pygame.draw.circle(surface, WHITE, (self.rect.centerx + (5 * self.facing), self.rect.y + 16), 3)

        self.ki_group.draw(surface)

# --- Health UI ---
def draw_health(surface, player:Player, x:int, y:int):
    W = 240
    hp_frac = player.hp / player.max_hp if player.max_hp else 0
    pygame.draw.rect(surface, GREY, (x, y, W, 24))
    bar_w = int(W * hp_frac)
    if bar_w > 0:
        r = int(_lerp(0, 220, 1 - hp_frac)); g = int(_lerp(200, 10, 1 - hp_frac))
        color = (r, g, 40)
        pygame.draw.rect(surface, color, (x, y, bar_w, 24))
    pygame.draw.rect(surface, BLACK, (x, y, W, 24), 2)
    txt = font_small.render(f"{player.name} ({player.char_key}) HP:{int(player.hp)}", True, WHITE)
    surface.blit(txt, (x+8, y-22))

# --- Background drawing ---
def draw_background(surface):
    # Use the globally loaded background_image
    global background_image 
    if background_image:
        surface.blit(background_image, (0,0))
        return
    surface.fill(SKY)
    # Simple colored background drawing for fallback
    pygame.draw.polygon(surface, MOUNTAIN, [(0,HEIGHT*0.6),(130,HEIGHT*0.28),(260,HEIGHT*0.6)])
    pygame.draw.polygon(surface, MOUNTAIN, [(220,HEIGHT*0.6),(420,HEIGHT*0.22),(640,HEIGHT*0.6)])
    pygame.draw.polygon(surface, (80,70,110), [(520,HEIGHT*0.6),(720,HEIGHT*0.3),(900,HEIGHT*0.6)])
    pygame.draw.ellipse(surface, (70,120,70), (-80, HEIGHT*0.6, 520, 220))
    pygame.draw.ellipse(surface, (60,100,60), (420, HEIGHT*0.6, 520, 240))
    for i in range(6):
        x = 60 + i*140
        pygame.draw.rect(surface, SILHOUETTE, (x, HEIGHT*0.58, 8, 60))
        pygame.draw.circle(surface, SILHOUETTE, (x+4, int(HEIGHT*0.56)), 22)

# --- AI helpers ---
def ai_decide(ai:Player, opponent:Player, t:float, difficulty:str):
    if ai.stun_timer > 0 or (ai.state == 'attack' and not ai.current_animation.done):
        ai.blocking = False
        return

    # Difficulty modifiers
    reaction_chance = 0.95 if difficulty == "HARD" else (0.75 if difficulty == "MEDIUM" else 0.5)
    aggressiveness = 0.9 if difficulty == "HARD" else (0.75 if difficulty == "MEDIUM" else 0.5)
    ki_fire_chance = 0.6 if difficulty == "HARD" else (0.4 if difficulty == "MEDIUM" else 0.25)

    # Defense: Block/Evade Ki
    ai.blocking = False
    for blast in opponent.ki_group.sprites():
        if random.random() < reaction_chance:
            if blast.rect.colliderect(ai.rect.inflate(100,60)):
                ai.blocking = True
                if ai.on_ground and random.random() < 0.35 * aggressiveness and ai.dash_cooldown <= 0:
                    ai.dashing = True; ai.dash_timer = DASH_TIME
                    ai.dash_cooldown = DASH_COOLDOWN
                    ai.vel.x = DASH_SPEED * (-1 if blast.direction>0 else 1)
                return

    dx = opponent.rect.centerx - ai.rect.centerx
    dist = abs(dx)
    ai.facing = 1 if dx > 0 else -1
    
    # Offensive Strategy
    if ai.ki_timer <= 0 and random.random() < ki_fire_chance:
        if dist > 140:
            if ai.charge > 30 and random.random() < 0.35: 
                charge_amount = min(ai.charge, MAX_CHARGE)
                ai.spawn_ki(ai.rect.centerx + 36*ai.facing, ai.rect.centery - 8, ai.facing, charge=charge_amount)
                ai.charge = 0.0
                ai.ki_timer = ai.ki_cooldown
            elif random.random() < 0.5:
                ai.spawn_ki(ai.rect.centerx + 26*ai.facing, ai.rect.centery - 8, ai.facing, charge=0.0)
                ai.ki_timer = int(ai.ki_cooldown * 0.85)
            return

    # Movement and Melee
    if random.random() < aggressiveness:
        if dist > 80:
            ai.vel.x += (1 if dx > 0 else -1) * (MOVE_ACCEL * 0.6)
            if random.random() < 0.03 and ai.on_ground:
                ai.vel.y = JUMP_SPEED; ai.on_ground = False
        elif dist < 60:
            ai.vel.x += ( -1 if dx > 0 else 1 ) * MOVE_ACCEL * 0.5
            if ai.attack_timer <= 0 and random.random() < 0.5:
                ai.attacking = True; ai.attack_timer = ATTACK_COOLDOWN
                if ai.facing == 1:
                    ai.attack_rect = pygame.Rect(ai.rect.right, ai.rect.top + int(ai.rect.height * 0.28), 44, 30)
                else:
                    ai.attack_rect = pygame.Rect(ai.rect.left - 44, ai.rect.top + int(ai.rect.height * 0.28), 44, 30)
                ai.set_state('attack')
        else:
            if random.random() < 0.012 and ai.charge < MAX_CHARGE * 0.7:
                ai.charge = min(MAX_CHARGE, ai.charge + random.uniform(6.0, 18.0))
            if random.random() < 0.02 and ai.dash_cooldown <= 0:
                ai.dashing = True; ai.dash_timer = DASH_TIME
                ai.dash_cooldown = DASH_COOLDOWN
                ai.vel.x = DASH_SPEED * ai.facing

def handle_ki_clashes(group1:pygame.sprite.Group, group2:pygame.sprite.Group):
    for b1 in group1.sprites():
        for b2 in group2.sprites():
            if b1.rect.colliderect(b2.rect):
                cx = int((b1.rect.centerx + b2.rect.centerx) // 2)
                cy = int((b1.rect.centery + b2.rect.centery) // 2)
                clashes.append({"x":cx, "y":cy, "t":0.18, "r": 18 + int((b1.charge + b2.charge)/6.0)})
                b1.kill(); b2.kill()

# --- Game Logic Functions ---

def start_game():
    global GAME_STATE, player1, player2, winner_text, clashes, shake_timer, selected_difficulty, selected_p1_char, selected_p2_char
    
    p1_controls = {'left':pygame.K_a, 'right':pygame.K_d, 'jump':pygame.K_w,
                   'attack':pygame.K_s, 'ki':pygame.K_q, 'block':pygame.K_e,
                   'dash':pygame.K_LSHIFT, 'charge':pygame.K_TAB}
    p2_controls = {'left':pygame.K_LEFT, 'right':pygame.K_RIGHT, 'jump':pygame.K_UP,
                   'attack':pygame.K_DOWN, 'ki':pygame.K_RCTRL, 'block':pygame.K_RSHIFT,
                   'dash':pygame.K_RALT, 'charge':pygame.K_SLASH}

    player1 = Player(100, selected_p1_char, p1_controls, name="Player 1", ai=False)
    player2 = Player(WIDTH-160, selected_p2_char, p2_controls, name=f"CPU ({selected_difficulty})", ai=True)
    
    winner_text = ""
    clashes = []
    shake_timer = 0.0
    GAME_STATE = PLAYING

# --- Menu Functions (Fully Defined) ---
menu_buttons: List[Button] = []

def init_menu_buttons():
    # FIX: Removed local definitions for menu coordinates and button size, using global constants instead.
    global menu_buttons, selected_difficulty, selected_p1_char, selected_p2_char, W_BTN, H_BTN, X_BASE_P1, Y_BASE_P1, X_BASE_P2, Y_BASE_P2, X_DIFF_BASE, Y_DIFF_BASE

    def set_easy(): global selected_difficulty; selected_difficulty = "EASY"; init_menu_buttons()
    def set_medium(): global selected_difficulty; selected_difficulty = "MEDIUM"; init_menu_buttons()
    def set_hard(): global selected_difficulty; selected_difficulty = "HARD"; init_menu_buttons()
    
    def set_p1_goku(): global selected_p1_char; selected_p1_char = "GOKU"; init_menu_buttons()
    def set_p1_gohan(): global selected_p1_char; selected_p1_char = "GOHAN"; init_menu_buttons()
    def set_p1_piccolo(): global selected_p1_char; selected_p1_char = "PICCOLO"; init_menu_buttons()
    
    def set_p2_goku(): global selected_p2_char; selected_p2_char = "GOKU"; init_menu_buttons()
    def set_p2_gohan(): global selected_p2_char; selected_p2_char = "GOHAN"; init_menu_buttons()
    def set_p2_piccolo(): global selected_p2_char; selected_p2_char = "PICCOLO"; init_menu_buttons()

    menu_buttons.clear()

    # START Button
    menu_buttons.append(Button(WIDTH//2 - 100, HEIGHT - 80, 200, 60, "START FIGHT", start_game, color=GREEN, text_color=WHITE))
    
    # P1 Character Selection
    menu_buttons.append(Button(X_BASE_P1, Y_BASE_P1, W_BTN, H_BTN, "GOKU", set_p1_goku, color=RED if selected_p1_char == "GOKU" else LIGHT_GREY))
    menu_buttons.append(Button(X_BASE_P1 + W_BTN + 10, Y_BASE_P1, W_BTN, H_BTN, "GOHAN", set_p1_gohan, color=YELLOW if selected_p1_char == "GOHAN" else LIGHT_GREY))
    menu_buttons.append(Button(X_BASE_P1 + W_BTN*2 + 20, Y_BASE_P1, W_BTN, H_BTN, "PICCOLO", set_p1_piccolo, color=GREEN if selected_p1_char == "PICCOLO" else LIGHT_GREY))

    # P2 Character Selection
    menu_buttons.append(Button(X_BASE_P2, Y_BASE_P2, W_BTN, H_BTN, "GOKU (CPU)", set_p2_goku, color=RED if selected_p2_char == "GOKU" else LIGHT_GREY))
    menu_buttons.append(Button(X_BASE_P2 + W_BTN + 10, Y_BASE_P2, W_BTN, H_BTN, "GOHAN (CPU)", set_p2_gohan, color=YELLOW if selected_p2_char == "GOHAN" else LIGHT_GREY))
    menu_buttons.append(Button(X_BASE_P2 + W_BTN*2 + 20, Y_BASE_P2, W_BTN, H_BTN, "PICCOLO (CPU)", set_p2_piccolo, color=GREEN if selected_p2_char == "PICCOLO" else LIGHT_GREY))

    # Difficulty Buttons
    menu_buttons.append(Button(X_DIFF_BASE, Y_DIFF_BASE, W_BTN, H_BTN, "EASY", set_easy, color=GREEN if selected_difficulty == "EASY" else LIGHT_GREY))
    menu_buttons.append(Button(X_DIFF_BASE + W_BTN + 10, Y_DIFF_BASE, W_BTN, H_BTN, "MEDIUM", set_medium, color=YELLOW if selected_difficulty == "MEDIUM" else LIGHT_GREY))
    menu_buttons.append(Button(X_DIFF_BASE + W_BTN*2 + 20, Y_DIFF_BASE, W_BTN, H_BTN, "HARD", set_hard, color=RED if selected_difficulty == "HARD" else LIGHT_GREY))

init_menu_buttons() # Initialize menu buttons on startup

def draw_menu(surface):
    draw_background(surface)
    
    # Title
    title_text = font_large.render("Anime Fighting Gauntlet", True, BLACK)
    surface.blit(title_text, (WIDTH//2 - title_text.get_width()//2, 50))
    
    # P1 Label
    p1_label = font_medium.render(f"P1 Character: {selected_p1_char}", True, DARK_RED)
    surface.blit(p1_label, (WIDTH//4 - p1_label.get_width()//2, 100))
    
    # P2 Label
    p2_label = font_medium.render(f"P2 Character: {selected_p2_char}", True, DARK_BLUE)
    surface.blit(p2_label, (WIDTH * 3 // 4 - p2_label.get_width()//2, 100))
    
    # Difficulty Label
    diff_label = font_medium.render(f"CPU Difficulty: {selected_difficulty}", True, BLACK)
    surface.blit(diff_label, (WIDTH//2 - diff_label.get_width()//2, HEIGHT // 2))

    # Draw all buttons
    for button in menu_buttons:
        button.draw(surface)

def handle_menu_events(event):
    for button in menu_buttons:
        button.handle_event(event)

# --- Game Over Functions ---
game_over_buttons: List[Button] = []
def init_game_over_buttons():
    global game_over_buttons
    
    def back_to_menu():
        global GAME_STATE
        GAME_STATE = MENU
        
    game_over_buttons.clear()
    game_over_buttons.append(Button(WIDTH//2 - 100, HEIGHT//2 + 80, 200, 50, "Restart / Change Character", back_to_menu, color=YELLOW, text_color=BLACK))

init_game_over_buttons()

def draw_game_over(surface):
    draw_background(surface)
    
    # Winner text
    text_surf = font_large.render(winner_text, True, RED)
    surface.blit(text_surf, (WIDTH//2 - text_surf.get_width()//2, HEIGHT//2 - 50))
    
    # Draw buttons
    for button in game_over_buttons:
        button.draw(surface)

def handle_game_over_events(event):
    for button in game_over_buttons:
        button.handle_event(event)

# --- Main Game Loop ---
def main():
    global GAME_STATE, player1, player2, shake_timer, shake_strength, winner_text
    
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        keys = pygame.key.get_pressed()
        
        for evt in pygame.event.get():
            if evt.type == pygame.QUIT:
                running = False
            
            # CRITICAL FIX: Ensure all state event handlers are defined
            if GAME_STATE == MENU:
                handle_menu_events(evt)
            elif GAME_STATE == GAME_OVER:
                handle_game_over_events(evt)

        # --- Update Logic (Check if players exist before updating) ---
        if GAME_STATE == PLAYING and player1 and player2:
            player1.handle_input(keys)
            ai_decide(player2, player1, pygame.time.get_ticks()/1000.0, selected_difficulty)
            
            player1.update(dt)
            player2.update(dt)

            # Collisions and Clashes
            handle_ki_clashes(player1.ki_group, player2.ki_group)

            # Melee collisions
            if player1.attacking and player1.attack_timer > 0 and player1.attack_rect.colliderect(player2.rect):
                damage = player1.melee_damage + (8 if player1.transformed else 0)
                hit = player2.take_damage(damage, source_dir = 1 if player1.facing>0 else -1, knockback_force=KNOCKBACK_FORCE)
                if hit: shake_timer = 0.12; shake_strength = 6
                
            if player2.attacking and player2.attack_timer > 0 and player2.attack_rect.colliderect(player1.rect):
                damage = player2.melee_damage + (6 if player2.transformed else 0)
                hit = player1.take_damage(damage, source_dir = 1 if player2.facing>0 else -1, knockback_force=KNOCKBACK_FORCE)
                if hit: shake_timer = 0.12; shake_strength = 6

            # Ki collisions
            for blast in list(player1.ki_group.sprites()):
                if blast.rect.colliderect(player2.rect):
                    damage = int(blast.damage * (1.5 if player1.transformed else 1.0))
                    player2.take_damage(damage, source_dir = 1 if player1.facing>0 else -1, knockback_force=KNOCKBACK_FORCE*0.5)
                    blast.kill(); shake_timer = 0.06; shake_strength = 3
                    
            for blast in list(player2.ki_group.sprites()):
                if blast.rect.colliderect(player1.rect):
                    damage = int(blast.damage * (1.5 if player2.transformed else 1.0))
                    player1.take_damage(damage, source_dir = 1 if player2.facing>0 else -1, knockback_force=KNOCKBACK_FORCE*0.5)
                    blast.kill(); shake_timer = 0.06; shake_strength = 3

            # Update visual clashes
            for c in list(clashes): c["t"] -= dt
            clashes[:] = [c for c in clashes if c["t"] > 0]


        # --- Screen Shake and Drawing ---
        sx = sy = 0
        if shake_timer > 0:
            shake_timer = max(0.0, shake_timer - dt)
            sx = int(random.uniform(-shake_strength, shake_strength))
            sy = int(random.uniform(-shake_strength*0.6, shake_strength*0.6))

        # Draw background image (now using the globally loaded background_image)
        draw_background(screen)

        if GAME_STATE == PLAYING and player1 and player2:
            player1.draw(screen)
            player2.draw(screen)

            # Draw clashes
            for c in clashes:
                alpha = int(200 * (c["t"] / 0.18))
                r = int(c["r"] * (c["t"] / 0.18 + 0.3))
                surf = pygame.Surface((r*2, r*2), pygame.SRCALPHA)
                pygame.draw.circle(surf, (255,255,220,alpha), (r, r), r)
                screen.blit(surf, (c["x"]-r + sx, c["y"]-r + sy), special_flags=pygame.BLEND_ADD)

            # Health UI
            draw_health(screen, player1, 18, 16)
            draw_health(screen, player2, WIDTH - 260, 16)

            # HUD Tip
            tip_font = pygame.font.Font(None, 16)
            tip = tip_font.render(f"P1: {player1.char_key} vs P2: {player2.char_key} (Diff: {selected_difficulty})", True, BLACK)
            screen.blit(tip, (12, HEIGHT - 22))

        elif GAME_STATE == MENU:
            draw_menu(screen)

        elif GAME_STATE == GAME_OVER:
            draw_game_over(screen)

        # Apply screen shake (by blitting the whole surface with an offset)
        if sx != 0 or sy != 0:
            final_surf = pygame.display.get_surface().copy()
            pygame.display.get_surface().fill(BLACK)
            pygame.display.get_surface().blit(final_surf, (sx, sy))
        
        pygame.display.flip()

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()