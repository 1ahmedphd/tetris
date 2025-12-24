import pygame
import pygame._sdl2
import argparse
from game import TetrisGame
from tetrominos import Tetromino
from heuristic_ai import find_best_move

def main(mode):
    if mode == 'human':
        run_human_mode()
    elif mode == 'ai':
        run_ai_mode()
    else:
        print(f"Unknown mode: {mode}")

def run_human_mode():
    pygame.init()

    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    window = pygame._sdl2.Window.from_display_module()
    window.maximize()
    pygame.display.set_caption("Tetris")

    game_rect = pygame.Rect(0, 0, 400, 800)
    game_rect.center = (screen.get_width() // 2, screen.get_height() // 2)

    CELL_SIZE = 40
    cols = game_rect.width // CELL_SIZE
    rows = game_rect.height // CELL_SIZE

    game = TetrisGame(cols, rows)

    DAS = 0.15
    ARR = 0.05
    left_pressed = False
    right_pressed = False
    left_timer = 0.0
    right_timer = 0.0
    left_repeat_timer = 0.0
    right_repeat_timer = 0.0

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = clock.tick(60) / 1000.0

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if not game.game_over:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_DOWN:
                        game.soft_drop_active = True
                    elif event.key == pygame.K_LEFT:
                        left_pressed = True
                        left_timer = 0.0
                        left_repeat_timer = 0.0
                        game.move(-1)
                    elif event.key == pygame.K_RIGHT:
                        right_pressed = True
                        right_timer = 0.0
                        right_repeat_timer = 0.0
                        game.move(1)
                    elif event.key == pygame.K_UP:
                        game.rotate()
                    elif event.key == pygame.K_LSHIFT:
                        game.hold()
                    elif event.key == pygame.K_SPACE:
                        game.hard_drop()
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_DOWN:
                        game.soft_drop_active = False
                    elif event.key == pygame.K_LEFT:
                        left_pressed = False
                    elif event.key == pygame.K_RIGHT:
                        right_pressed = False

        if not game.game_over and game.current_piece:
            if left_pressed:
                left_timer += dt
                if left_timer >= DAS:
                    left_repeat_timer += dt
                    if left_repeat_timer >= ARR:
                        game.move(-1)
                        left_repeat_timer = 0.0
            else:
                left_timer = 0.0
            if right_pressed:
                right_timer += dt
                if right_timer >= DAS:
                    right_repeat_timer += dt
                    if right_repeat_timer >= ARR:
                        game.move(1)
                        right_repeat_timer = 0.0
            else:
                right_timer = 0.0

        game.update(dt)

        screen.fill((30, 30, 30))
        draw_game(screen, game, game_rect, CELL_SIZE)

        if game.game_over:
            overlay = pygame.Surface((game_rect.width, game_rect.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (game_rect.left, game_rect.top))

        pygame.display.flip()

    pygame.quit()

def run_training_mode():
    print("Training mode started.")
    game = TetrisGame(cols=10, rows=20)
    state_dims = (10, 10, 10)  # agg_height, holes, bumpiness
    action_size = 7
    agent = RLAgent(state_dims, action_size)
    agent.train(game, episodes=500000)
    print("Training finished.")

def run_execution_mode():
    print("Execution mode started.")
    game = TetrisGame(cols=10, rows=20)
    state_dims = (10, 10, 10)
    action_size = 7
    agent = RLAgent(state_dims, action_size)
    agent.load_model()

    # Visualization for execution
    pygame.init()

    screen = pygame.display.set_mode((1280, 720), pygame.RESIZABLE)
    window = pygame._sdl2.Window.from_display_module()
    window.maximize()
    pygame.display.set_caption("Tetris - AI Mode")

    game_rect = pygame.Rect(0, 0, 400, 800)
    game_rect.center = (screen.get_width() // 2, screen.get_height() // 2)

    CELL_SIZE = 40
    cols = game_rect.width // CELL_SIZE
    rows = game_rect.height // CELL_SIZE

    game = TetrisGame(cols, rows)

    clock = pygame.time.Clock()
    running = True
    while running:
        dt = clock.tick(10) / 1000.0 # Slow down for visualization

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

        if not game.game_over:
            rotation, col, use_hold = find_best_move(game)

            if use_hold:
                game.hold()

            for _ in range(rotation):
                game.rotate()

            current_col = game.current_piece.position[0]
            move = col - current_col
            for _ in range(abs(move)):
                game.move(1 if move > 0 else -1)

            game.hard_drop()

        game.update(dt)

        screen.fill((30, 30, 30))
        draw_game(screen, game, game_rect, CELL_SIZE)

        if game.game_over:
            overlay = pygame.Surface((game_rect.width, game_rect.height), pygame.SRCALPHA)
            overlay.fill((0, 0, 0, 180))
            screen.blit(overlay, (game_rect.left, game_rect.top))

        pygame.display.flip()

    pygame.quit()

def draw_game(screen, game, game_rect, cell_size):
    pygame.draw.rect(screen, (200, 200, 200), game_rect, 2, border_radius=10)
    grid_color = (80, 80, 80)
    for i in range(1, game.cols):
        x = game_rect.left + i * cell_size
        pygame.draw.line(screen, grid_color, (x, game_rect.top), (x, game_rect.bottom), 1)
    for j in range(1, game.rows):
        y = game_rect.top + j * cell_size
        pygame.draw.line(screen, grid_color, (game_rect.left, y), (game_rect.right, y), 1)

    for r in range(game.rows):
        for c in range(game.cols):
            color = game.grid[r][c]
            if color:
                rect = pygame.Rect(game_rect.left + c * cell_size, game_rect.top + r * cell_size, cell_size, cell_size)
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (0,0,0), rect, 1)

    if game.current_piece:
        draw_piece(screen, game.current_piece, game_rect, cell_size)
        draw_ghost_piece(screen, game, game_rect, cell_size)

    draw_ui(screen, game, game_rect)

def draw_piece(screen, piece, game_rect, cell_size):
    for sy, row in enumerate(piece.shape):
        for sx, cell in enumerate(row):
            if cell:
                px = game_rect.left + (piece.position[0] + sx) * cell_size
                py = game_rect.top + (piece.position[1] + sy) * cell_size
                rect = pygame.Rect(px, py, cell_size, cell_size)
                pygame.draw.rect(screen, piece.color, rect)
                pygame.draw.rect(screen, (0,0,0), rect, 1)

def draw_ghost_piece(screen, game, game_rect, cell_size):
    if not game.current_piece: return
    
    ghost = Tetromino(game.current_piece.shape_type)
    ghost.shape = [row[:] for row in game.current_piece.shape]
    ghost.set_position(game.current_piece.position[0], game.current_piece.position[1])

    while game.can_place_piece(ghost, ghost.position[0], ghost.position[1] + 1):
        ghost.move(0, 1)

    for sy, row in enumerate(ghost.shape):
        for sx, cell in enumerate(row):
            if cell:
                px = game_rect.left + (ghost.position[0] + sx) * cell_size
                py = game_rect.top + (ghost.position[1] + sy) * cell_size
                rect = pygame.Rect(px, py, cell_size, cell_size)
                pygame.draw.rect(screen, (200, 200, 200), rect, 2)

def draw_ui(screen, game, game_rect):
    PREVIEW_COUNT = 5
    PREVIEW_CELL = 14
    PREVIEW_BOX = PREVIEW_CELL * 4
    PREVIEW_SPACING = 8
    preview_margin = 20

    HOLD_BOX_SIZE = PREVIEW_CELL * 4
    hold_margin = 20
    hold_x = game_rect.left - hold_margin - HOLD_BOX_SIZE - 30
    hold_y = game_rect.top + hold_margin
    hold_panel_width = HOLD_BOX_SIZE + hold_margin * 2
    hold_panel_height = HOLD_BOX_SIZE + hold_margin * 2
    hold_panel_rect = pygame.Rect(hold_x, hold_y, hold_panel_width, hold_panel_height)

    pygame.draw.rect(screen, (40, 40, 40), hold_panel_rect, border_radius=6)
    pygame.draw.rect(screen, (120, 120, 120), hold_panel_rect, 2, border_radius=6)

    font = pygame.font.SysFont(None, 24)
    text_surface = font.render("HOLD", True, (200, 200, 200))
    text_rect = text_surface.get_rect(center=(hold_x + hold_panel_width // 2, hold_y + hold_margin // 2))
    screen.blit(text_surface, text_rect)

    if game.held_piece_type:
        draw_preview_shape(screen, game.held_piece_type, game.SHAPE_COLORS, hold_x + hold_margin, hold_y + hold_margin, PREVIEW_CELL)

    preview_x = game_rect.right + preview_margin
    preview_y = game_rect.top + preview_margin
    panel_width = PREVIEW_BOX + preview_margin * 2
    panel_height = PREVIEW_COUNT * PREVIEW_BOX + (PREVIEW_COUNT - 1) * PREVIEW_SPACING + preview_margin * 2
    panel_rect = pygame.Rect(preview_x, preview_y, panel_width, panel_height)

    pygame.draw.rect(screen, (40, 40, 40), panel_rect, border_radius=6)
    pygame.draw.rect(screen, (120, 120, 120), panel_rect, 2, border_radius=6)

    upcoming = game.peek_next_shapes(PREVIEW_COUNT)
    for idx, shape_type in enumerate(upcoming):
        box_top = preview_y + preview_margin + idx * (PREVIEW_BOX + PREVIEW_SPACING)
        box_left = preview_x + preview_margin
        small_rect = pygame.Rect(box_left, box_top, PREVIEW_BOX, PREVIEW_BOX)
        pygame.draw.rect(screen, (60, 60, 60), small_rect)
        draw_preview_shape(screen, shape_type, game.SHAPE_COLORS, box_left, box_top, PREVIEW_CELL)

    score_surf = font.render(f"SCORE: {game.score}", True, (200, 200, 200))
    lvl_surf = font.render(f"LEVEL: {game.level}", True, (200, 200, 200))
    screen.blit(score_surf, (preview_x, preview_y + 400))
    screen.blit(lvl_surf, (preview_x, preview_y + 430))

def draw_preview_shape(screen, shape_type, colors, x, y, cell_size):
    shape = Tetromino.SHAPES[shape_type]
    shape_h = len(shape)
    shape_w = len(shape[0])
    x_offset = (4 - shape_w) // 2
    y_offset = (4 - shape_h) // 2
    color = colors.get(shape_type, (255, 255, 255))

    for sy, row in enumerate(shape):
        for sx, cell in enumerate(row):
            if cell:
                px = x + (x_offset + sx) * cell_size
                py = y + (y_offset + sy) * cell_size
                rect = pygame.Rect(px, py, cell_size, cell_size)
                pygame.draw.rect(screen, color, rect)
                pygame.draw.rect(screen, (0,0,0), rect, 1)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Tetris AI")
    parser.add_argument('--mode', type=str, default='human', choices=['human', 'ai'],
                        help='Mode to run the game in.')
    args = parser.parse_args()
    main(args.mode)
