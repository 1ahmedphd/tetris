import pygame
import pygame._sdl2
import pygame
import pygame._sdl2
from tetrominos import *
import random

pygame.init()

screen = pygame.display.set_mode(
    (1280, 720), pygame.RESIZABLE
)

window = pygame._sdl2.Window.from_display_module()
window.maximize()

pygame.display.set_caption("Tetris")


game_rect = pygame.Rect(screen.get_width() // 2, screen.get_height() // 2, 400, 800)
game_rect.center = (screen.get_width() // 2, screen.get_height() // 2)

# grid and cell sizing
CELL_SIZE = 40
cols = game_rect.width // CELL_SIZE
rows = game_rect.height // CELL_SIZE

# initialize empty grid: rows x cols (None == empty, color tuple == filled)
grid = [[None for _ in range(cols)] for _ in range(rows)]

_next_pieces = []
held_piece_type = None
has_held = False

def _fill_next_pieces_if_needed():
    global _next_pieces
    if len(_next_pieces) < 7:
        new_pieces = list(Tetromino.SHAPES.keys())
        random.shuffle(new_pieces)
        _next_pieces.extend(new_pieces)

def get_next_shape():
    _fill_next_pieces_if_needed()
    return _next_pieces.pop(0)

def peek_next_shapes(n=5):
    _fill_next_pieces_if_needed()
    return _next_pieces[:n]
# simple color map for tetrominos
def controls(move):
    pass
SHAPE_COLORS = {
    'I': (0, 240, 240),
    'O': (240, 240, 0),
    'T': (160, 0, 240),
    'S': (0, 240, 0),
    'Z': (240, 0, 0),
    'J': (0, 0, 240),
    'L': (240, 160, 0),
}

# movement helpers and soft-drop settings
FALL_INTERVAL_SOFT = 0.05
soft_drop_active = False

def can_place_piece(piece, x, y):
    """Return True if piece can be placed with its top-left at (x, y) on the grid.
    Negative y is allowed (piece partly above the playfield).
    """
    for sy, row in enumerate(piece.shape):
        for sx, cell in enumerate(row):
            if not cell:
                continue
            r = y + sy
            c = x + sx
            if c < 0 or c >= cols:
                return False
            if r >= rows:
                return False
            if r >= 0 and grid[r][c] is not None:
                return False
    return True

# DAS/ARR (delayed auto-shift / auto-repeat) and scoring
DAS = 0.15  # seconds before auto-repeat starts
ARR = 0.05   # seconds between repeated moves
left_pressed = False
right_pressed = False
left_timer = 0.0
right_timer = 0.0
left_repeat_timer = 0.0
right_repeat_timer = 0.0

score = 0
level = 0
lines_cleared_total = 0

# Note: we use the Tetromino class from tetrominos.py for active pieces.
# Active piece instances will have their position set via set_position(x, y)
# and will be assigned a .shape_type and .color attribute when spawned.

def spawn_piece_from_shape(shape_type):
    # center spawn based on shape width
    shape = Tetromino.SHAPES[shape_type]
    shape_w = len(shape[0])
    spawn_col = max(0, cols // 2 - shape_w // 2)
    t = Tetromino(shape_type)
    # attach metadata used elsewhere
    t.shape_type = shape_type
    t.color = SHAPE_COLORS.get(shape_type, (255, 255, 255))
    t.set_position(spawn_col, -2)
    return t

def spawn_piece():
    shape_type = get_next_shape()
    return spawn_piece_from_shape(shape_type)

def lock_piece(piece):
    global score, level, lines_cleared_total, has_held, game_over
    has_held = False
    # lock into grid at a snapped integer position so blocks don't go out of bounds
    shape_h = len(piece.shape)
    # compute a lock row clamped so the piece fits inside the grid
    lock_row = int(piece.position[1])
    max_lock_row = rows - shape_h
    if lock_row > max_lock_row:
        lock_row = max_lock_row
    # also ensure lock_row is at least -shape_h (so negative values remain possible)
    min_lock_row = -shape_h
    if lock_row < min_lock_row:
        lock_row = min_lock_row
    # snap piece to the locked row
    piece.set_position(piece.position[0], lock_row)
    # write piece blocks into the grid
    overflow = False
    for sy, row in enumerate(piece.shape):
        for sx, cell in enumerate(row):
            if cell:
                r = lock_row + sy
                c = piece.position[0] + sx
                # if any block is above the visible playfield, mark game over
                if r < 0:
                    overflow = True
                if 0 <= r < rows and 0 <= c < cols:
                    grid[r][c] = piece.color

    # line clear detection (run once after placing the whole piece)
    cleared = 0
    new_grid = []
    # scan from bottom to top, keep non-full rows
    for rr in range(rows - 1, -1, -1):
        if all(grid[rr][cc] is not None for cc in range(cols)):
            cleared += 1
        else:
            new_grid.append(grid[rr])
    if cleared > 0:
        # rebuild grid with empty rows on top
        for _ in range(cleared):
            new_grid.append([None for _ in range(cols)])
        new_grid.reverse()
        grid[:] = new_grid
        # scoring
        base_scores = {1: 100, 2: 300, 3: 500, 4: 800}
        score += base_scores.get(cleared, 0) * (level + 1)
        lines_cleared_total += cleared
        level = lines_cleared_total // 10
    # if any block was placed above the visible playfield, trigger game over
    if overflow:
        game_over = True
    return True


def restart_game():
    """Reset game state to start a new game."""
    global grid, _next_pieces, held_piece_type, has_held, current_piece
    global score, level, lines_cleared_total, fall_timer, soft_drop_active
    global left_pressed, right_pressed, left_timer, right_timer
    global left_repeat_timer, right_repeat_timer, game_over

    cols_local = cols
    rows_local = rows
    grid = [[None for _ in range(cols_local)] for _ in range(rows_local)]
    _next_pieces = []
    held_piece_type = None
    has_held = False
    current_piece = None
    score = 0
    level = 0
    lines_cleared_total = 0
    fall_timer = 0.0
    soft_drop_active = False
    # lock timer and reset counters
    global lock_timer, lock_resets, on_ground
    lock_timer = 0.0
    lock_resets = 0
    on_ground = False
    left_pressed = False
    right_pressed = False
    left_timer = 0.0
    right_timer = 0.0
    left_repeat_timer = 0.0
    right_repeat_timer = 0.0
    game_over = False

# discrete fall settings: move exactly one cell per interval
FALL_INTERVAL = 0.5  # seconds per cell (lower = faster)
fall_timer = 0.0
# lock delay: how long a piece may rest on the ground before locking
LOCK_DELAY = 0.5  # seconds (increase to give player more time to slide/rotate)
lock_timer = 0.0
# limit how many times a lock can be reset while the piece is resting
LOCK_RESET_LIMIT = 15
lock_resets = 0
# whether the current piece is resting on the stack/floor (cannot move down)
on_ground = False

clock = pygame.time.Clock()
current_piece = None
game_over = False
running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        # Only process gameplay input when not game over
        if not game_over:
            if event.type == pygame.KEYDOWN:
                # soft-drop start
                if event.key == pygame.K_DOWN:
                    soft_drop_active = True
                # discrete lateral movement/rotation/hard-drop when a piece is active
                elif current_piece is not None:
                    if event.key == pygame.K_LEFT:
                        # start left DAS/ARR
                        left_pressed = True
                        left_timer = 0.0
                        left_repeat_timer = 0.0
                        x, y = current_piece.position
                        if can_place_piece(current_piece, x - 1, y):
                            current_piece.set_position(x - 1, y)
                            # only reset lock timer while piece is resting, and only up to the reset limit
                            if on_ground and lock_resets < LOCK_RESET_LIMIT:
                                lock_timer = 0.0
                                lock_resets += 1
                    elif event.key == pygame.K_RIGHT:
                        # start right DAS/ARR
                        right_pressed = True
                        right_timer = 0.0
                        right_repeat_timer = 0.0
                        x, y = current_piece.position
                        if can_place_piece(current_piece, x + 1, y):
                            current_piece.set_position(x + 1, y)
                            # only reset lock timer while piece is resting, and only up to the reset limit
                            if on_ground and lock_resets < LOCK_RESET_LIMIT:
                                lock_timer = 0.0
                                lock_resets += 1
                    elif event.key == pygame.K_UP:
                        # rotate, try basic wall-kick offsets, revert if none fit
                        current_piece.rotate()
                        x, y = current_piece.position
                        if not can_place_piece(current_piece, x, y):
                            kicked = False
                            for dx in (-1, 1, -2, 2):
                                if can_place_piece(current_piece, x + dx, y):
                                    current_piece.set_position(x + dx, y)
                                    kicked = True
                                    break
                            if not kicked:
                                # revert by rotating 3 times
                                current_piece.rotate()
                                current_piece.rotate()
                                current_piece.rotate()
                        else:
                            # successful rotate; reset lock timer if piece is resting and resets remain
                            if on_ground and lock_resets < LOCK_RESET_LIMIT:
                                lock_timer = 0.0
                                lock_resets += 1
                    elif event.key == pygame.K_LSHIFT and not has_held:
                        if held_piece_type is None:
                            held_piece_type = current_piece.shape_type
                            current_piece = spawn_piece()
                            # reset lock state for the newly spawned piece
                            lock_timer = 0.0
                            lock_resets = 0
                            on_ground = False
                        else:
                            # Swap
                            previous_held_piece = held_piece_type
                            held_piece_type = current_piece.shape_type
                            current_piece = spawn_piece_from_shape(previous_held_piece)
                            lock_timer = 0.0
                            lock_resets = 0
                            on_ground = False
                        if not can_place_piece(current_piece, current_piece.position[0], current_piece.position[1]):
                            game_over = True # Game over
                        has_held = True
                    elif event.key == pygame.K_SPACE:
                        # hard drop
                        x, y = current_piece.position
                        while can_place_piece(current_piece, x, y + 1):
                            y += 1
                        current_piece.set_position(x, y)
                        # lock immediately
                        lock_piece(current_piece)
                        current_piece = None
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_DOWN:
                    soft_drop_active = False
                elif event.key == pygame.K_LEFT:
                    left_pressed = False
                    left_timer = 0.0
                    left_repeat_timer = 0.0
                elif event.key == pygame.K_RIGHT:
                    right_pressed = False
                    right_timer = 0.0
                    right_repeat_timer = 0.0
        # when game_over is True we don't process further input (freeze)
    dt = clock.tick(60) / 1000.0

    screen.fill((30, 30, 30))

    # draw game area before flipping the display
    # draw the outer rect
    pygame.draw.rect(screen, (200, 200, 200), game_rect, 2, border_radius=10)

    # draw grid lines
    grid_color = (80, 80, 80)
    for i in range(1, cols):
        x = game_rect.left + i * CELL_SIZE
        pygame.draw.line(screen, grid_color, (x, game_rect.top), (x, game_rect.bottom), 1)
    for j in range(1, rows):
        y = game_rect.top + j * CELL_SIZE
        pygame.draw.line(screen, grid_color, (game_rect.left, y), (game_rect.right, y), 1)
    
    # --- Preview and Hold Box Settings ---
    PREVIEW_COUNT = 5
    PREVIEW_CELL = 14
    PREVIEW_BOX = PREVIEW_CELL * 4  # display area for each tetromino (4x4)
    PREVIEW_SPACING = 8
    preview_margin = 20
    # -----------------------------------

    # Draw hold box on the left side of the playfield
    HOLD_BOX_SIZE = PREVIEW_CELL * 4
    hold_margin = 20 # Reusing preview_margin
    hold_x = game_rect.left - hold_margin - HOLD_BOX_SIZE - 30
    hold_y = game_rect.top + hold_margin

    # panel background for hold box
    hold_panel_width = HOLD_BOX_SIZE + hold_margin * 2
    hold_panel_height = HOLD_BOX_SIZE + hold_margin * 2
    hold_panel_rect = pygame.Rect(hold_x, hold_y, hold_panel_width, hold_panel_height)
    pygame.draw.rect(screen, (40, 40, 40), hold_panel_rect, border_radius=6)
    pygame.draw.rect(screen, (120, 120, 120), hold_panel_rect, 2, border_radius=6)

    # Add text "HOLD"
    font = pygame.font.SysFont(None, 24)
    text_surface = font.render("HOLD", True, (200, 200, 200))
    text_rect = text_surface.get_rect(center=(hold_x + hold_panel_width // 2, hold_y + hold_margin // 2))
    screen.blit(text_surface, text_rect)

    # Placeholder for the held piece (will be `None` for now)
    if held_piece_type is not None:
        shape = Tetromino.SHAPES[held_piece_type]
        shape_h = len(shape)
        shape_w = len(shape[0])
        # center the shape by computing offset in cells (within 4x4)
        x_offset_cells = (4 - shape_w) // 2
        y_offset_cells = (4 - shape_h) // 2

        color = SHAPE_COLORS.get(held_piece_type, (255, 255, 255))
        box_left = hold_x + hold_margin
        box_top = hold_y + hold_margin
        for sy, row in enumerate(shape):
            for sx, cell in enumerate(row):
                if not cell:
                    continue
                px = box_left + (x_offset_cells + sx) * PREVIEW_CELL
                py = box_top + (y_offset_cells + sy) * PREVIEW_CELL
                rect = pygame.Rect(px, py, PREVIEW_CELL, PREVIEW_CELL)
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (0, 0, 0), rect, 1)

    # draw next-piece preview on the right side of the playfield

    preview_x = game_rect.right + preview_margin
    preview_y = game_rect.top + preview_margin

    # panel background
    panel_width = PREVIEW_BOX + preview_margin * 2
    panel_height = PREVIEW_COUNT * PREVIEW_BOX + (PREVIEW_COUNT - 1) * PREVIEW_SPACING + preview_margin * 2
    panel_rect = pygame.Rect(preview_x, preview_y, panel_width, panel_height)
    pygame.draw.rect(screen, (40, 40, 40), panel_rect, border_radius=6)
    pygame.draw.rect(screen, (120, 120, 120), panel_rect, 2, border_radius=6)

    upcoming = peek_next_shapes(PREVIEW_COUNT)
    for idx, shape_type in enumerate(upcoming):
        box_top = preview_y + preview_margin + idx * (PREVIEW_BOX + PREVIEW_SPACING)
        box_left = preview_x + preview_margin
        # draw small background for this preview
        small_rect = pygame.Rect(box_left, box_top, PREVIEW_BOX, PREVIEW_BOX)
        pygame.draw.rect(screen, (60, 60, 60), small_rect)

        # draw the shape centered in the 4x4 preview box
        shape = Tetromino.SHAPES[shape_type]
        shape_h = len(shape)
        shape_w = len(shape[0])
        # center the shape by computing offset in cells (within 4x4)
        x_offset_cells = (4 - shape_w) // 2
        y_offset_cells = (4 - shape_h) // 2

        color = SHAPE_COLORS.get(shape_type, (255, 255, 255))
        for sy, row in enumerate(shape):
            for sx, cell in enumerate(row):
                if not cell:
                    continue
                px = box_left + (x_offset_cells + sx) * PREVIEW_CELL
                py = box_top + (y_offset_cells + sy) * PREVIEW_CELL
                rect = pygame.Rect(px, py, PREVIEW_CELL, PREVIEW_CELL)
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (0, 0, 0), rect, 1)

    # draw score & level near the preview
    font = pygame.font.SysFont(None, 24)
    score_surf = font.render(f"SCORE: {score}", True, (200, 200, 200))
    lvl_surf = font.render(f"LEVEL: {level}", True, (200, 200, 200))
    screen.blit(score_surf, (preview_x, preview_y + 400))
    screen.blit(lvl_surf, (preview_x, preview_y + 430))

    # spawn a piece if needed (don't spawn after game over)
    if not game_over and current_piece is None:
        current_piece = spawn_piece()
        # reset lock state for the newly spawned piece
        lock_timer = 0.0
        lock_resets = 0
        on_ground = False
        if not can_place_piece(current_piece, current_piece.position[0], current_piece.position[1]):
            game_over = True # Game over
    # We'll handle falling, drawing and preview using a single check of current_piece.
    # Use a snapshot variable so we only check `current_piece is not None` once.
    piece_snapshot = None
    if current_piece is not None:
        piece = current_piece
        locked_flag = False
        # step-based fall: accumulate time and move exactly one cell when interval passes
        fall_timer += dt
        # use soft-drop interval if active
        effective_interval = FALL_INTERVAL_SOFT if soft_drop_active else FALL_INTERVAL

        # compute whether the piece can move down from current position (check each frame)
        base_row = int(piece.position[1])
        can_move_down = True
        for sy, row in enumerate(piece.shape):
            for sx, cell in enumerate(row):
                if not cell:
                    continue
                r = base_row + sy
                c = piece.position[0] + sx
                new_r = r + 1
                if new_r >= rows or (0 <= new_r < rows and grid[new_r][c] is not None):
                    can_move_down = False
                    break
            if not can_move_down:
                break

        # manage lock timer: accumulate time while piece rests; reset when it can move
        if can_move_down:
            # piece is not resting; clear on_ground state and lock timer
            if on_ground:
                on_ground = False
            lock_timer = 0.0
        else:
            # piece is resting on something
            if not on_ground:
                # just landed
                on_ground = True
                lock_resets = 0
            lock_timer += dt
            if lock_timer >= LOCK_DELAY:
                locked_flag = lock_piece(piece)

        # move down on interval if possible
        if fall_timer >= effective_interval:
            fall_timer -= effective_interval
            if can_move_down:
                piece.set_position(piece.position[0], base_row + 1)

        # discrete input is handled via KEYDOWN events; soft-drop state is tracked separately
        

        # if piece didn't lock, keep a snapshot for drawing and previewing
        if not locked_flag:
            piece_snapshot = piece
        else:
            # remove the active piece
            current_piece = None

    # draw locked grid cells
    for r in range(rows):
        for c in range(cols):
            color = grid[r][c]
            if color is not None:
                rect = pygame.Rect(game_rect.left + c * CELL_SIZE,
                                   game_rect.top + r * CELL_SIZE,
                                   CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (0, 0, 0), rect, 1)

    # DAS/ARR handling for left/right auto-repeat
    if current_piece is not None:
        if left_pressed:
            left_timer += dt
            if left_timer >= DAS:
                left_repeat_timer += dt
                if left_repeat_timer >= ARR:
                    x, y = current_piece.position
                    if can_place_piece(current_piece, x - 1, y):
                        current_piece.set_position(x - 1, y)
                        if on_ground and lock_resets < LOCK_RESET_LIMIT:
                            lock_timer = 0.0
                            lock_resets += 1
                    left_repeat_timer = 0.0
        else:
            left_timer = 0.0
            left_repeat_timer = 0.0

        if right_pressed:
            right_timer += dt
            if right_timer >= DAS:
                right_repeat_timer += dt
                if right_repeat_timer >= ARR:
                    x, y = current_piece.position
                    if can_place_piece(current_piece, x + 1, y):
                        current_piece.set_position(x + 1, y)
                        if on_ground and lock_resets < LOCK_RESET_LIMIT:
                            lock_timer = 0.0
                            lock_resets += 1
                    right_repeat_timer = 0.0
        else:
            right_timer = 0.0
            right_repeat_timer = 0.0

    # draw the current piece and its landing preview using the snapshot
    if piece_snapshot is not None:
        # draw current falling piece (grid-aligned)
        for sy, row in enumerate(piece_snapshot.shape):
            for sx, cell in enumerate(row):
                if not cell:
                    continue
                px = game_rect.left + (piece_snapshot.position[0] + sx) * CELL_SIZE
                py = game_rect.top + (piece_snapshot.position[1] + sy) * CELL_SIZE
                rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(screen, piece_snapshot.color, rect)
                pygame.draw.rect(screen, (0, 0, 0), rect, 1)

        # draw preview of where the piece will land
        drop_y = piece_snapshot.position[1]
        base_row = int(drop_y)
        while True:
            can_move = True
            for sy, row in enumerate(piece_snapshot.shape):
                for sx, cell in enumerate(row):
                    if not cell:
                        continue
                    r = base_row + sy
                    c = piece_snapshot.position[0] + sx
                    new_r = r + 1
                    # collision with floor or occupied cell
                    if new_r >= rows or (0 <= new_r < rows and grid[new_r][c] is not None):
                        can_move = False
                        break
                if not can_move:
                    break
            if can_move:
                drop_y += 1
                base_row += 1
            else:
                break
        # draw the preview at drop_y
        for sy, row in enumerate(piece_snapshot.shape):
            for sx, cell in enumerate(row):
                if not cell:
                    continue
                px = game_rect.left + (piece_snapshot.position[0] + sx) * CELL_SIZE
                py = game_rect.top + (drop_y + sy) * CELL_SIZE
                rect = pygame.Rect(px, py, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(screen, (200, 200, 200), rect, 2)
    # if game over, draw overlay and instructions
    if game_over:
        overlay = pygame.Surface((game_rect.width, game_rect.height), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 180))
        screen.blit(overlay, (game_rect.left, game_rect.top))
    pygame.display.flip()

pygame.quit()