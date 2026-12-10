
import pygame
import math
import random
import sys

pygame.init()

# ==================================================
# THE LAST THIEF
# ==================================================

WIDTH, HEIGHT = 1100, 700
FPS = 60

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("THE LAST THIEF")
clock = pygame.time.Clock()

WORLD_W, WORLD_H = 1800, 1300

FONT = pygame.font.SysFont("consolas", 20)
SMALL = pygame.font.SysFont("consolas", 15)
BIG = pygame.font.SysFont("consolas", 48, bold=True)

WHITE = (240, 240, 240)
BLACK = (8, 10, 16)
GOLD = (245, 190, 65)
RED = (235, 55, 55)
GREEN = (75, 220, 135)
ROAD = (36, 40, 48)
GRASS = (30, 51, 38)

# ==================================================
# GAME VARIABLES
# ==================================================

scene = "menu"

money = 0
items_stolen = 0
required_money = 1000

suspicion = 0

police_called = False
police_arrived = False

police_timer = 0
police_search_timer = 0

arrested = False
won = False

message = ""
message_timer = 0

sprinting = False
crouching = False
hidden = False

current_house = None

# ==================================================
# PLAYER
# ==================================================

player = pygame.Rect(400, 950, 25, 32)

interior_player = pygame.Rect(520, 575, 24, 30)

# ==================================================
# HOUSES
# ==================================================

houses = [
    {
        "name": "THE OLD VILLA",
        "rect": pygame.Rect(200, 180, 260, 190),
        "door": pygame.Rect(310, 350, 40, 20),
        "loot": [
            {"name": "Diamond Necklace", "value": 500,
             "pos": (350, 280), "stolen": False},
            {"name": "Gold Watch", "value": 250,
             "pos": (680, 270), "stolen": False},
            {"name": "Cash Bundle", "value": 150,
             "pos": (700, 570), "stolen": False},
        ]
    },
    {
        "name": "MODERN HOUSE",
        "rect": pygame.Rect(700, 180, 280, 190),
        "door": pygame.Rect(820, 350, 40, 20),
        "loot": [
            {"name": "Rare Painting", "value": 600,
             "pos": (350, 280), "stolen": False},
            {"name": "Diamond Ring", "value": 400,
             "pos": (680, 270), "stolen": False},
            {"name": "Cash Bundle", "value": 200,
             "pos": (700, 570), "stolen": False},
        ]
    },
    {
        "name": "RICH MANSION",
        "rect": pygame.Rect(1200, 180, 300, 190),
        "door": pygame.Rect(1330, 350, 40, 20),
        "loot": [
            {"name": "Golden Trophy", "value": 450,
             "pos": (350, 280), "stolen": False},
            {"name": "Diamond Necklace", "value": 700,
             "pos": (680, 270), "stolen": False},
            {"name": "Luxury Watch", "value": 350,
             "pos": (700, 570), "stolen": False},
        ]
    }
]

van = pygame.Rect(370, 1080, 90, 45)

# ==================================================
# INTERIOR LAYOUT
# ==================================================

# Furniture blocks movement.
furniture = [
    pygame.Rect(80, 100, 250, 110),
    pygame.Rect(420, 100, 150, 100),
    pygame.Rect(760, 100, 180, 130),
    pygame.Rect(100, 390, 140, 140),
    pygame.Rect(420, 420, 200, 100),
    pygame.Rect(800, 420, 150, 120),
]

# Hiding places.
# The interaction zones are slightly larger than the furniture.

hide_spots = [
    {
        "name": "WARDROBE",
        "rect": pygame.Rect(100, 390, 140, 140),
        "zone": pygame.Rect(65, 350, 210, 220),
        "color": (100, 65, 43)
    },
    {
        "name": "UNDER THE BED",
        "rect": pygame.Rect(760, 100, 180, 130),
        "zone": pygame.Rect(725, 65, 250, 200),
        "color": (90, 65, 55)
    }
]

# ==================================================
# GUARDS
# ==================================================

def make_guards():
    return [
        {
            "pos": [350.0, 300.0],
            "route": [
                (350, 300),
                (650, 300),
                (650, 570),
                (350, 570)
            ],
            "target": 1,
            "direction": (1, 0),
            "speed": 1.15,
            "alert": 0
        },
        {
            "pos": [780.0, 340.0],
            "route": [
                (780, 340),
                (700, 570),
                (350, 350),
                (350, 300)
            ],
            "target": 1,
            "direction": (-1, 0),
            "speed": 0.9,
            "alert": 0
        }
    ]

guards = make_guards()

# ==================================================
# HELPER FUNCTIONS
# ==================================================

def draw_text(text, font, color, x, y):
    image = font.render(text, True, color)
    screen.blit(image, (x, y))


def set_message(text):
    global message, message_timer
    message = text
    message_timer = 180


def distance(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def angle_difference(a, b):
    return (a - b + 180) % 360 - 180


def get_angle(direction):
    return math.degrees(
        math.atan2(direction[1], direction[0])
    )


def move_rect(rect, dx, dy, obstacles):
    rect.x += round(dx)

    for obstacle in obstacles:
        if rect.colliderect(obstacle):
            if dx > 0:
                rect.right = obstacle.left
            elif dx < 0:
                rect.left = obstacle.right

    rect.y += round(dy)

    for obstacle in obstacles:
        if rect.colliderect(obstacle):
            if dy > 0:
                rect.bottom = obstacle.top
            elif dy < 0:
                rect.top = obstacle.bottom


def near_rect(player_rect, target_rect, extra=0):
    return player_rect.colliderect(target_rect.inflate(extra * 2, extra * 2))


# ==================================================
# LIGHTING
# ==================================================

def darkness_overlay():
    overlay = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    overlay.fill((3, 6, 17, 195))
    screen.blit(overlay, (0, 0))


def draw_guard_light(x, y, radius=130):
    light = pygame.Surface(
        (radius * 2, radius * 2),
        pygame.SRCALPHA
    )

    for r in range(radius, 0, -5):
        alpha = int(
            95 * (1 - r / radius) ** 1.4
        )

        pygame.draw.circle(
            light,
            (255, 190, 90, alpha),
            (radius, radius),
            r
        )

    screen.blit(
        light,
        (int(x - radius), int(y - radius)),
        special_flags=pygame.BLEND_RGBA_ADD
    )


# ==================================================
# PLAYER DRAWING
# ==================================================

def draw_player(rect):
    pygame.draw.ellipse(
        screen,
        (0, 0, 0),
        (rect.x - 4, rect.y + 24, 33, 9)
    )

    if hidden:
        return

    pygame.draw.rect(
        screen,
        (45, 105, 160),
        (rect.x + 3, rect.y + 10, 19, 19),
        border_radius=5
    )

    pygame.draw.circle(
        screen,
        (220, 180, 145),
        (rect.centerx, rect.y + 8),
        9
    )

    pygame.draw.arc(
        screen,
        (10, 15, 25),
        (rect.x + 3, rect.y - 2, 20, 17),
        math.pi,
        math.pi * 2,
        5
    )


# ==================================================
# GUARD DRAWING
# ==================================================

def draw_guard_vision(guard):
    x, y = guard["pos"]
    angle = get_angle(guard["direction"])

    points = [(x, y)]

    for a in range(-34, 35, 3):
        rad = math.radians(angle + a)

        points.append((
            x + math.cos(rad) * 190,
            y + math.sin(rad) * 190
        ))

    points.append((x, y))

    vision = pygame.Surface(
        (WIDTH, HEIGHT),
        pygame.SRCALPHA
    )

    color = (255, 190, 50, 75)

    if guard["alert"] > 0:
        color = (255, 35, 35, 105)

    pygame.draw.polygon(
        vision,
        color,
        points
    )

    screen.blit(vision, (0, 0))


def draw_guard(guard):
    x, y = guard["pos"]

    pygame.draw.ellipse(
        screen,
        (0, 0, 0),
        (int(x - 13), int(y + 17), 28, 8)
    )

    # Uniform
    pygame.draw.rect(
        screen,
        (155, 45, 45),
        (int(x - 10), int(y + 7), 20, 24),
        border_radius=4
    )

    # Head
    pygame.draw.circle(
        screen,
        (210, 170, 135),
        (int(x), int(y)),
        10
    )

    # Cap
    pygame.draw.arc(
        screen,
        (30, 35, 45),
        (int(x - 11), int(y - 10), 22, 15),
        math.pi,
        math.pi * 2,
        5
    )


# ==================================================
# GUARD PATROL AND DETECTION
# ==================================================

def can_guard_see_player(guard):
    gx, gy = guard["pos"]
    px, py = interior_player.center

    dist = distance((gx, gy), (px, py))

    if dist > 190:
        return False

    player_angle = math.degrees(
        math.atan2(py - gy, px - gx)
    )

    guard_angle = get_angle(guard["direction"])

    if abs(angle_difference(player_angle, guard_angle)) > 34:
        return False

    # Furniture blocks line of sight.
    # Sample points along the line between guard and player.

    for step in range(1, 12):
        t = step / 12

        sx = gx + (px - gx) * t
        sy = gy + (py - gy) * t

        for obstacle in furniture:
            if obstacle.collidepoint(sx, sy):
                return False

    return True


def call_police():
    global police_called, police_timer

    if police_called:
        return

    police_called = True
    police_timer = 8 * FPS

    set_message("A GUARD CALLED THE POLICE! HIDE NOW!")


def update_guards():
    global suspicion

    if hidden or police_arrived:
        return

    player_center = interior_player.center
    spotted = False

    for guard in guards:

        pos = guard["pos"]
        target = guard["route"][guard["target"]]

        dx = target[0] - pos[0]
        dy = target[1] - pos[1]

        dist = math.hypot(dx, dy)

        if dist < 5:
            guard["target"] = (
                guard["target"] + 1
            ) % len(guard["route"])

        else:
            pos[0] += dx / dist * guard["speed"]
            pos[1] += dy / dist * guard["speed"]

            guard["direction"] = (
                dx / dist,
                dy / dist
            )

        if can_guard_see_player(guard):
            spotted = True
            guard["alert"] = 30

            if crouching:
                suspicion += 0.18
            else:
                suspicion += 0.65

        else:
            guard["alert"] = max(
                0,
                guard["alert"] - 1
            )

        # Sprinting creates noise.
        if sprinting and distance(
            guard["pos"],
            player_center
        ) < 110:
            suspicion += 0.12

    if not spotted:
        suspicion = max(0, suspicion - 0.10)

    suspicion = min(100, suspicion)

    if suspicion >= 100:
        call_police()


# ==================================================
# POLICE SYSTEM
# ==================================================

def update_police():
    global police_timer
    global police_arrived
    global police_search_timer
    global arrested
    global suspicion
    global police_called

    if not police_called:
        return

    if not police_arrived:
        police_timer -= 1

        if police_timer <= 0:
            police_arrived = True
            police_search_timer = 10 * FPS

            if hidden:
                set_message("POLICE ARRIVED... THEY ARE SEARCHING!")
            else:
                arrested = True
                set_message("THE POLICE CAUGHT YOU!")

    else:
        if hidden:
            police_search_timer -= 1

            if police_search_timer <= 0:
                police_called = False
                police_arrived = False
                suspicion = 0

                for guard in guards:
                    guard["alert"] = 0

                set_message("POLICE LEFT. YOU SURVIVED!")

        else:
            arrested = True


# ==================================================
# WORLD DRAWING
# ==================================================

def draw_world(camera_x, camera_y):
    screen.fill(GRASS)

    # Roads
    pygame.draw.rect(
        screen,
        ROAD,
        (0 - camera_x, 500 - camera_y, WORLD_W, 180)
    )

    pygame.draw.rect(
        screen,
        ROAD,
        (550 - camera_x, 0 - camera_y, 160, WORLD_H)
    )

    # Road markings
    for x in range(0, WORLD_W, 100):
        pygame.draw.rect(
            screen,
            (190, 185, 150),
            (x - camera_x, 585 - camera_y, 45, 4)
        )

    # Houses
    for house in houses:
        r = house["rect"].move(-camera_x, -camera_y)

        pygame.draw.rect(
            screen,
            (20, 20, 25),
            r.move(7, 8),
            border_radius=8
        )

        pygame.draw.rect(
            screen,
            (115, 80, 60),
            r,
            border_radius=8
        )

        roof = [
            (r.left - 15, r.top + 10),
            (r.centerx, r.top - 60),
            (r.right + 15, r.top + 10)
        ]

        pygame.draw.polygon(
            screen,
            (65, 40, 42),
            roof
        )

        pygame.draw.polygon(
            screen,
            (135, 85, 65),
            roof,
            3
        )

        # Windows
        for wx in (r.left + 40, r.right - 80):
            pygame.draw.rect(
                screen,
                (30, 35, 45),
                (wx, r.top + 65, 45, 55)
            )

            pygame.draw.rect(
                screen,
                (95, 75, 55),
                (wx + 4, r.top + 69, 37, 47)
            )

        # Door
        door = house["door"].move(
            -camera_x,
            -camera_y
        )

        pygame.draw.rect(
            screen,
            (45, 25, 20),
            door,
            border_radius=3
        )

        pygame.draw.circle(
            screen,
            GOLD,
            (door.right - 7, door.centery),
            3
        )

        draw_text(
            house["name"],
            SMALL,
            WHITE,
            r.x + 10,
            r.bottom + 8
        )

    # Trees
    trees = [
        (100, 250), (550, 300), (1050, 300),
        (1550, 250), (150, 800), (800, 800),
        (1450, 850), (1000, 1100)
    ]

    for x, y in trees:
        sx = x - camera_x
        sy = y - camera_y

        pygame.draw.circle(
            screen,
            (20, 35, 25),
            (sx, sy + 8),
            27
        )

        pygame.draw.circle(
            screen,
            (35, 75, 45),
            (sx, sy),
            25
        )

    # Getaway van
    vr = van.move(-camera_x, -camera_y)

    pygame.draw.rect(
        screen,
        (15, 22, 28),
        vr,
        border_radius=8
    )

    pygame.draw.rect(
        screen,
        (55, 75, 85),
        vr.inflate(-10, -10),
        border_radius=5
    )

    pygame.draw.rect(
        screen,
        (15, 20, 28),
        (vr.x + 50, vr.y + 7, 28, 28),
        border_radius=4
    )

    draw_text(
        "GETAWAY VAN",
        SMALL,
        WHITE,
        vr.x - 8,
        vr.y - 20
    )


# ==================================================
# INTERIOR DRAWING
# ==================================================

def draw_interior():
    screen.fill((55, 45, 38))

    pygame.draw.rect(
        screen,
        (105, 80, 60),
        (35, 35, 1030, 630)
    )

    # Floor tiles
    for x in range(40, 1060, 55):
        pygame.draw.line(
            screen,
            (115, 90, 70),
            (x, 35),
            (x, 665)
        )

    for y in range(35, 670, 55):
        pygame.draw.line(
            screen,
            (115, 90, 70),
            (35, y),
            (1065, y)
        )

    # Walls
    pygame.draw.rect(screen, (30, 25, 25), (20, 20, 1060, 25))
    pygame.draw.rect(screen, (30, 25, 25), (20, 20, 25, 660))
    pygame.draw.rect(screen, (30, 25, 25), (1055, 20, 25, 660))

    # Furniture
    pygame.draw.rect(
        screen, (100, 60, 42),
        (80, 100, 250, 110), border_radius=9
    )

    pygame.draw.rect(
        screen, (145, 100, 65),
        (420, 100, 150, 100), border_radius=7
    )

    # Bed
    pygame.draw.rect(
        screen, (65, 45, 38),
        (760, 100, 180, 130), border_radius=8
    )

    pygame.draw.rect(
        screen, (160, 145, 130),
        (770, 110, 160, 105), border_radius=8
    )

    # Wardrobe
    pygame.draw.rect(
        screen, (90, 55, 35),
        (100, 390, 140, 140), border_radius=5
    )

    pygame.draw.line(
        screen, (150, 100, 60),
        (170, 390), (170, 530), 3
    )

    pygame.draw.circle(
        screen, GOLD, (160, 455), 3
    )

    # Dining table
    pygame.draw.rect(
        screen, (110, 70, 42),
        (420, 420, 200, 100), border_radius=8
    )

    # Cabinet
    pygame.draw.rect(
        screen, (75, 50, 40),
        (800, 420, 150, 120), border_radius=5
    )

    # Exit door
    pygame.draw.rect(
        screen, (40, 22, 18),
        (490, 620, 120, 45)
    )

    draw_text(
        "EXIT",
        SMALL,
        WHITE,
        530,
        632
    )

    # Loot
    for item in current_house["loot"]:
        if item["stolen"]:
            continue

        x, y = item["pos"]

        pygame.draw.circle(
            screen,
            GOLD,
            (x, y),
            12
        )

        pygame.draw.circle(
            screen,
            (255, 245, 190),
            (x - 3, y - 3),
            4
        )

        pygame.draw.circle(
            screen,
            (35, 25, 15),
            (x, y),
            14,
            2
        )

    # Draw guards and vision cones
    for guard in guards:
        draw_guard_vision(guard)

    for guard in guards:
        gx, gy = guard["pos"]
        draw_guard_light(gx, gy, 130)

    for guard in guards:
        draw_guard(guard)

    draw_player(interior_player)

    # Hiding visual
    if hidden:
        draw_text(
            "HIDDEN",
            FONT,
            GREEN,
            WIDTH // 2 - 40,
            80
        )


# ==================================================
# INTERACTIONS
# ==================================================

def interact():
    global scene
    global current_house
    global interior_player
    global money, items_stolen
    global hidden

    if scene == "world":

        for house in houses:
            if near_rect(player, house["door"], 35):

                current_house = house

                interior_player.center = (540, 575)

                hidden = False
                scene = "interior"

                # Reset guards for this visit
                guards[:] = make_guards()

                set_message(
                    "Sneak inside. Avoid the guards!"
                )

                return

    elif scene == "interior":

        if hidden:
            hidden = False
            set_message("You left your hiding spot.")
            return

        # Hiding places
        for spot in hide_spots:

            if near_rect(interior_player, spot["zone"]):
                hidden = True
                set_message(
                    f"HIDDEN: {spot['name']}"
                )
                return

        # Exit
        exit_rect = pygame.Rect(490, 610, 120, 55)

        if near_rect(interior_player, exit_rect, 20):
            scene = "world"
            hidden = False

            # Return outside the house
            house = current_house

            player.center = (
                house["door"].centerx,
                house["door"].bottom + 35
            )

            set_message("You escaped the house.")
            return

        # Steal loot
        for item in current_house["loot"]:

            if item["stolen"]:
                continue

            loot_rect = pygame.Rect(
                item["pos"][0] - 18,
                item["pos"][1] - 18,
                36,
                36
            )

            if near_rect(interior_player, loot_rect, 12):

                item["stolen"] = True

                money += item["value"]
                items_stolen += 1

                set_message(
                    f"STOLEN: {item['name']} +${item['value']}"
                )

                return


# ==================================================
# HUD
# ==================================================

def draw_hud():
    panel = pygame.Rect(15, 15, 350, 105)

    pygame.draw.rect(
        screen,
        (8, 12, 20),
        panel,
        border_radius=10
    )

    pygame.draw.rect(
        screen,
        (65, 75, 90),
        panel,
        2,
        border_radius=10
    )

    draw_text(
        f"LOOT: ${money}",
        FONT,
        GOLD,
        30,
        27
    )

    draw_text(
        f"ITEMS: {items_stolen}",
        SMALL,
        WHITE,
        30,
        60
    )

    draw_text(
        f"TARGET: ${required_money}",
        SMALL,
        WHITE,
        30,
        85
    )

    # Suspicion bar
    pygame.draw.rect(
        screen,
        (25, 20, 25),
        (WIDTH - 280, 25, 245, 24),
        border_radius=5
    )

    fill = int(
        241 * suspicion / 100
    )

    if fill > 0:
        pygame.draw.rect(
            screen,
            RED,
            (WIDTH - 278, 27, fill, 20),
            border_radius=4
        )

    draw_text(
        "SUSPICION",
        SMALL,
        WHITE,
        WIDTH - 280,
        55
    )

    # Message
    if message_timer > 0:
        image = FONT.render(
            message,
            True,
            WHITE
        )

        box = pygame.Rect(
            0, 0,
            image.get_width() + 30,
            40
        )

        box.center = (
            WIDTH // 2,
            HEIGHT - 45
        )

        pygame.draw.rect(
            screen,
            (8, 12, 20),
            box,
            border_radius=8
        )

        screen.blit(
            image,
            (box.x + 15, box.y + 9)
        )

    # Controls
    draw_text(
        "WASD: MOVE",
        SMALL,
        WHITE,
        20,
        HEIGHT - 90
    )

    draw_text(
        "SHIFT: SPRINT",
        SMALL,
        WHITE,
        20,
        HEIGHT - 70
    )

    draw_text(
        "CTRL: CROUCH",
        SMALL,
        WHITE,
        20,
        HEIGHT - 50
    )

    draw_text(
        "E: INTERACT / HIDE",
        SMALL,
        WHITE,
        20,
        HEIGHT - 30
    )


# ==================================================
# POLICE ALERT DISPLAY
# ==================================================

def draw_police_status():
    if not police_called:
        return

    if not police_arrived:

        seconds = max(
            0,
            math.ceil(police_timer / FPS)
        )

        pygame.draw.rect(
            screen,
            (70, 10, 15),
            (WIDTH // 2 - 175, 130, 350, 65),
            border_radius=9
        )

        draw_text(
            "POLICE CALLED!",
            FONT,
            RED,
            WIDTH // 2 - 100,
            140
        )

        draw_text(
            f"ARRIVING IN: {seconds}s",
            SMALL,
            WHITE,
            WIDTH // 2 - 80,
            170
        )

    else:

        draw_text(
            "POLICE SEARCHING THE HOUSE",
            FONT,
            RED,
            WIDTH // 2 - 175,
            140
        )


# ==================================================
# MENU
# ==================================================

def draw_menu():
    screen.fill((8, 12, 22))

    for _ in range(45):
        x = random.randint(0, WIDTH)
        y = random.randint(0, HEIGHT)

        pygame.draw.circle(
            screen,
            (35, 45, 60),
            (x, y),
            2
        )

    title = BIG.render(
        "THE LAST THIEF",
        True,
        GOLD
    )

    screen.blit(
        title,
        title.get_rect(
            center=(WIDTH // 2, 200)
        )
    )

    draw_text(
        "ONE NIGHT. THREE HOUSES. ONE BIG SCORE.",
        FONT,
        WHITE,
        290,
        275
    )

    draw_text(
        "STEAL VALUABLES. AVOID THE GUARDS. ESCAPE.",
        SMALL,
        (170, 180, 195),
        340,
        320
    )

    pygame.draw.rect(
        screen,
        (30, 45, 65),
        (390, 410, 320, 65),
        border_radius=12
    )

    pygame.draw.rect(
        screen,
        GOLD,
        (390, 410, 320, 65),
        2,
        border_radius=12
    )

    draw_text(
        "PRESS ENTER TO PLAY",
        FONT,
        GOLD,
        435,
        432
    )

    draw_text(
        "WASD: MOVE | SHIFT: SPRINT | CTRL: CROUCH",
        SMALL,
        WHITE,
        300,
        540
    )

    draw_text(
        "E: STEAL / ENTER / HIDE / LEAVE HIDING SPOT",
        SMALL,
        WHITE,
        300,
        570
    )


# ==================================================
# RESET GAME
# ==================================================

def reset_game():
    global scene, money, items_stolen
    global suspicion, police_called, police_arrived
    global police_timer, police_search_timer
    global arrested, won, hidden
    global current_house, guards

    scene = "menu"

    money = 0
    items_stolen = 0
    suspicion = 0

    police_called = False
    police_arrived = False

    police_timer = 0
    police_search_timer = 0

    arrested = False
    won = False
    hidden = False

    current_house = None

    guards = make_guards()

    player.center = (400, 950)

    for house in houses:
        for item in house["loot"]:
            item["stolen"] = False


# ==================================================
# MAIN GAME LOOP
# ==================================================

running = True

while running:

    dt = clock.tick(FPS)

    for event in pygame.event.get():

        if event.type == pygame.QUIT:
            running = False

        if event.type == pygame.KEYDOWN:

            if scene == "menu":
                if event.key == pygame.K_RETURN:
                    scene = "world"

            elif scene == "world":
                if event.key == pygame.K_e:
                    interact()

            elif scene == "interior":
                if event.key == pygame.K_e:
                    interact()

                if event.key == pygame.K_ESCAPE and not police_called:
                    scene = "world"
                    hidden = False

                    player.center = (
                        current_house["door"].centerx,
                        current_house["door"].bottom + 35
                    )

            if event.key == pygame.K_r and (arrested or won):
                reset_game()

    keys = pygame.key.get_pressed()

    sprinting = (
        keys[pygame.K_LSHIFT]
        or keys[pygame.K_RSHIFT]
    )

    crouching = (
        keys[pygame.K_LCTRL]
        or keys[pygame.K_RCTRL]
    )

    # ==================================================
    # WORLD MOVEMENT
    # ==================================================

    if scene == "world" and not arrested and not won:

        speed = 4.2 if sprinting else 2.5

        if crouching:
            speed = 1.35

        dx = 0
        dy = 0

        if keys[pygame.K_w] or keys[pygame.K_UP]:
            dy -= speed

        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            dy += speed

        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            dx -= speed

        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            dx += speed

        if dx and dy:
            dx *= 0.707
            dy *= 0.707

        player.x += round(dx)
        player.y += round(dy)

        player.clamp_ip(
            pygame.Rect(
                0, 0,
                WORLD_W,
                WORLD_H
            )
        )

    # ==================================================
    # INTERIOR MOVEMENT
    # ==================================================

    if scene == "interior" and not arrested and not won:

        if not hidden and not police_arrived:

            speed = 3.5 if sprinting else 2.2

            if crouching:
                speed = 1.15

            dx = 0
            dy = 0

            if keys[pygame.K_w] or keys[pygame.K_UP]:
                dy -= speed

            if keys[pygame.K_s] or keys[pygame.K_DOWN]:
                dy += speed

            if keys[pygame.K_a] or keys[pygame.K_LEFT]:
                dx -= speed

            if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
                dx += speed

            if dx and dy:
                dx *= 0.707
                dy *= 0.707

            move_rect(
                interior_player,
                dx,
                dy,
                furniture
            )

            interior_player.clamp_ip(
                pygame.Rect(45, 45, 1010, 565)
            )

            update_guards()

        update_police()

    # ==================================================
    # WORLD DRAWING
    # ==================================================

    if scene == "menu":

        draw_menu()

    elif scene == "world":

        camera_x = max(
            0,
            min(
                player.centerx - WIDTH // 2,
                WORLD_W - WIDTH
            )
        )

        camera_y = max(
            0,
            min(
                player.centery - HEIGHT // 2,
                WORLD_H - HEIGHT
            )
        )

        draw_world(camera_x, camera_y)

        # Completely dark night.
        # No streetlights and no player light.
        darkness_overlay()

        draw_player(
            player.move(-camera_x, -camera_y)
        )

        for house in houses:
            if near_rect(player, house["door"], 35):
                draw_text(
                    "PRESS E TO ENTER",
                    FONT,
                    GOLD,
                    WIDTH // 2 - 100,
                    HEIGHT - 120
                )

        # Escape at the van
        if near_rect(player, van, 20):

            if money >= required_money:
                won = True
            else:
                set_message(
                    f"YOU NEED ${required_money - money} MORE!"
                )

        draw_hud()

        draw_text(
            "OBJECTIVE: STEAL $1000 AND ESCAPE",
            SMALL,
            GOLD,
            WIDTH - 350,
            HEIGHT - 35
        )

    # ==================================================
    # INTERIOR DRAWING
    # ==================================================

    elif scene == "interior":

        draw_interior()

        # Darken the entire interior.
        darkness_overlay()

        # Only guards have lights.
        for guard in guards:
            gx, gy = guard["pos"]
            draw_guard_light(gx, gy, 130)

        # Keep guard vision visible in the dark.
        for guard in guards:
            draw_guard_vision(guard)

        # Draw guards again over their lights.
        for guard in guards:
            draw_guard(guard)

        # Player has no light.
        draw_player(interior_player)

        # Hiding prompt
        if not hidden:
            for spot in hide_spots:
                if near_rect(interior_player, spot["zone"]):
                    draw_text(
                        "PRESS E TO HIDE",
                        FONT,
                        GREEN,
                        WIDTH // 2 - 95,
                        HEIGHT - 125
                    )

        else:
            draw_text(
                "YOU ARE HIDING - PRESS E TO LEAVE",
                FONT,
                GREEN,
                WIDTH // 2 - 190,
                HEIGHT - 125
            )

        draw_hud()
        draw_police_status()

    # ==================================================
    # ARREST SCREEN
    # ==================================================

    if arrested:

        screen.fill((12, 5, 10))

        draw_text(
            "YOU GOT ARRESTED!",
            BIG,
            RED,
            330,
            230
        )

        draw_text(
            "The police caught you during the robbery.",
            FONT,
            WHITE,
            300,
            320
        )

        draw_text(
            f"LOOT LOST: ${money}",
            FONT,
            GOLD,
            425,
            375
        )

        draw_text(
            "PRESS R TO RESTART",
            FONT,
            WHITE,
            410,
            455
        )

    # ==================================================
    # WIN SCREEN
    # ==================================================

    if won:

        screen.fill((8, 15, 20))

        draw_text(
            "THE PERFECT HEIST!",
            BIG,
            GOLD,
            310,
            220
        )

        draw_text(
            f"TOTAL LOOT: ${money}",
            FONT,
            WHITE,
            430,
            310
        )

        draw_text(
            f"ITEMS STOLEN: {items_stolen}",
            FONT,
            WHITE,
            430,
            350
        )

        draw_text(
            "YOU ESCAPED THE CITY.",
            FONT,
            GREEN,
            385,
            420
        )

        draw_text(
            "PRESS R TO PLAY AGAIN",
            SMALL,
            WHITE,
            420,
            500
        )

    # ==================================================
    # MESSAGE TIMER
    # ==================================================

    if message_timer > 0:
        message_timer -= 1

    pygame.display.flip()


pygame.quit()
sys.exit()
