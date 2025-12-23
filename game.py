import pygame
from tetrominos import Tetromino
import random

class TetrisGame:
    def __init__(self, cols=10, rows=20):
        self.cols = cols
        self.rows = rows
        self.grid = [[None for _ in range(cols)] for _ in range(rows)]
        self._next_pieces = []
        self.held_piece_type = None
        self.has_held = False
        self.current_piece = None
        self.score = 0
        self.level = 0
        self.lines_cleared_total = 0
        self.game_over = False

        self.fall_timer = 0.0
        self.soft_drop_active = False
        self.lock_timer = 0.0
        self.lock_resets = 0
        self.on_ground = False

        self.SHAPE_COLORS = {
            'I': (0, 240, 240),
            'O': (240, 240, 0),
            'T': (160, 0, 240),
            'S': (0, 240, 0),
            'Z': (240, 0, 0),
            'J': (0, 0, 240),
            'L': (240, 160, 0),
        }

        self.FALL_INTERVAL = 0.5
        self.FALL_INTERVAL_SOFT = 0.05
        self.LOCK_DELAY = 0.5
        self.LOCK_RESET_LIMIT = 15

        self.restart_game()

    def _fill_next_pieces_if_needed(self):
        if len(self._next_pieces) < 7:
            new_pieces = list(Tetromino.SHAPES.keys())
            random.shuffle(new_pieces)
            self._next_pieces.extend(new_pieces)

    def get_next_shape(self):
        self._fill_next_pieces_if_needed()
        return self._next_pieces.pop(0)

    def peek_next_shapes(self, n=5):
        self._fill_next_pieces_if_needed()
        return self._next_pieces[:n]

    def can_place_piece(self, piece, x, y):
        for sy, row in enumerate(piece.shape):
            for sx, cell in enumerate(row):
                if not cell:
                    continue
                r = y + sy
                c = x + sx
                if c < 0 or c >= self.cols:
                    return False
                if r >= self.rows:
                    return False
                if r >= 0 and self.grid[r][c] is not None:
                    return False
        return True

    def spawn_piece_from_shape(self, shape_type):
        shape = Tetromino.SHAPES[shape_type]
        shape_w = len(shape[0])
        spawn_col = max(0, self.cols // 2 - shape_w // 2)
        t = Tetromino(shape_type)
        t.shape_type = shape_type
        t.color = self.SHAPE_COLORS.get(shape_type, (255, 255, 255))
        t.set_position(spawn_col, -2)
        return t

    def spawn_piece(self):
        shape_type = self.get_next_shape()
        return self.spawn_piece_from_shape(shape_type)

    def lock_piece(self, piece):
        self.has_held = False
        shape_h = len(piece.shape)
        lock_row = int(piece.position[1])
        max_lock_row = self.rows - shape_h
        if lock_row > max_lock_row:
            lock_row = max_lock_row
        min_lock_row = -shape_h
        if lock_row < min_lock_row:
            lock_row = min_lock_row
        piece.set_position(piece.position[0], lock_row)

        overflow = False
        for sy, row in enumerate(piece.shape):
            for sx, cell in enumerate(row):
                if cell:
                    r = lock_row + sy
                    c = piece.position[0] + sx
                    if r < 0:
                        overflow = True
                    if 0 <= r < self.rows and 0 <= c < self.cols:
                        self.grid[r][c] = piece.color

        cleared = 0
        new_grid = []
        for rr in range(self.rows - 1, -1, -1):
            if all(self.grid[rr][cc] is not None for cc in range(self.cols)):
                cleared += 1
            else:
                new_grid.append(self.grid[rr])

        if cleared > 0:
            for _ in range(cleared):
                new_grid.append([None for _ in range(self.cols)])
            new_grid.reverse()
            self.grid[:] = new_grid
            base_scores = {1: 100, 2: 300, 3: 500, 4: 800}
            self.score += base_scores.get(cleared, 0) * (self.level + 1)
            self.lines_cleared_total += cleared
            self.level = self.lines_cleared_total // 10

        if overflow:
            self.game_over = True

        self.current_piece = None
        return cleared

    def restart_game(self):
        self.grid = [[None for _ in range(self.cols)] for _ in range(self.rows)]
        self._next_pieces = []
        self.held_piece_type = None
        self.has_held = False
        self.current_piece = self.spawn_piece()
        self.score = 0
        self.level = 0
        self.lines_cleared_total = 0
        self.fall_timer = 0.0
        self.soft_drop_active = False
        self.lock_timer = 0.0
        self.lock_resets = 0
        self.on_ground = False
        self.game_over = False

    def update(self, dt):
        if self.game_over:
            return

        if self.current_piece is None:
            self.current_piece = self.spawn_piece()
            if not self.can_place_piece(self.current_piece, self.current_piece.position[0], self.current_piece.position[1]):
                self.game_over = True
            return

        self.fall_timer += dt
        effective_interval = self.FALL_INTERVAL_SOFT if self.soft_drop_active else self.FALL_INTERVAL

        can_move_down = self.can_place_piece(self.current_piece, self.current_piece.position[0], self.current_piece.position[1] + 1)

        if can_move_down:
            if self.on_ground:
                self.on_ground = False
            self.lock_timer = 0.0
        else:
            if not self.on_ground:
                self.on_ground = True
                self.lock_resets = 0
            self.lock_timer += dt
            if self.lock_timer >= self.LOCK_DELAY:
                self.lock_piece(self.current_piece)
                return

        if self.fall_timer >= effective_interval:
            self.fall_timer -= effective_interval
            if can_move_down:
                self.current_piece.move(0, 1)

    def move(self, dx):
        if self.current_piece and self.can_place_piece(self.current_piece, self.current_piece.position[0] + dx, self.current_piece.position[1]):
            self.current_piece.move(dx, 0)
            if self.on_ground and self.lock_resets < self.LOCK_RESET_LIMIT:
                self.lock_timer = 0.0
                self.lock_resets += 1

    def rotate(self):
        if self.current_piece:
            self.current_piece.rotate()
            x, y = self.current_piece.position
            if not self.can_place_piece(self.current_piece, x, y):
                kicked = False
                for dx in (-1, 1, -2, 2):
                    if self.can_place_piece(self.current_piece, x + dx, y):
                        self.current_piece.set_position(x + dx, y)
                        kicked = True
                        break
                if not kicked:
                    self.current_piece.rotate()
                    self.current_piece.rotate()
                    self.current_piece.rotate()
            elif self.on_ground and self.lock_resets < self.LOCK_RESET_LIMIT:
                self.lock_timer = 0.0
                self.lock_resets += 1

    def hold(self):
        if self.current_piece and not self.has_held:
            if self.held_piece_type is None:
                self.held_piece_type = self.current_piece.shape_type
                self.current_piece = self.spawn_piece()
            else:
                previous_held_piece = self.held_piece_type
                self.held_piece_type = self.current_piece.shape_type
                self.current_piece = self.spawn_piece_from_shape(previous_held_piece)

            self.lock_timer = 0.0
            self.lock_resets = 0
            self.on_ground = False
            self.has_held = True
            if not self.can_place_piece(self.current_piece, self.current_piece.position[0], self.current_piece.position[1]):
                self.game_over = True

    def hard_drop(self):
        if self.current_piece:
            x, y = self.current_piece.position
            while self.can_place_piece(self.current_piece, x, y + 1):
                y += 1
            self.current_piece.set_position(x, y)
            return self.lock_piece(self.current_piece)
        return 0

    def get_state(self):
        """Returns a representation of the game state for the AI."""
        # This is a simple representation. More features could be added.
        grid_state = [[(0,0,0) if cell is None else cell for cell in row] for row in self.grid]
        return {
            'grid': grid_state,
            'current_piece': self.current_piece.shape_type if self.current_piece else None,
            'next_pieces': self.peek_next_shapes(5),
            'held_piece': self.held_piece_type,
            'score': self.score,
            'game_over': self.game_over
        }

    def step(self, action):
        """
        Takes an action from the AI and updates the game state.
        Returns the new state, reward, and whether the game is over.
        """
        lines_cleared = 0
        # Actions could be defined as: 0: left, 1: right, 2: rotate, 3: down, 4: hold, 5: hard_drop
        if action == 0:
            self.move(-1)
        elif action == 1:
            self.move(1)
        elif action == 2:
            self.rotate()
        elif action == 3: # soft drop
             self.soft_drop_active = True
             self.update(self.FALL_INTERVAL_SOFT * 2) # Simulate a small time step for the drop
             self.soft_drop_active = False
        elif action == 4:
            self.hold()
        elif action == 5:
            lines_cleared = self.hard_drop()
        elif action == 6: # Do nothing
            pass

        # Update game logic
        self.update(self.FALL_INTERVAL)

        # Enhanced reward structure
        agg_height_bin, holes_bin, _ = self.get_state_features()
        reward = 1 + (lines_cleared ** 2) * self.cols - (holes_bin * 2) - (agg_height_bin ** 2) # Penalize heavily for height
        if self.game_over:
            reward = -10 # Penalty for losing

        return self.get_state(), reward, self.game_over

    def reset(self):
        """Resets the game to its initial state."""
        self.restart_game()
        return self.get_state()

    def get_state_features(self):
        heights = [0] * self.cols
        for c in range(self.cols):
            for r in range(self.rows):
                if self.grid[r][c]:
                    heights[c] = self.rows - r
                    break

        agg_height = sum(heights)
        holes = 0
        bumpiness = 0

        for r in range(self.rows):
            row_holes = 0
            first_block = -1
            last_block = -1
            for c in range(self.cols):
                if self.grid[r][c]:
                    if first_block == -1:
                        first_block = c
                    last_block = c

            if first_block != -1:
                for c in range(first_block, last_block):
                    if not self.grid[r][c]:
                        row_holes += 1
            holes += row_holes

        for c in range(self.cols - 1):
            bumpiness += abs(heights[c] - heights[c+1])

        # Discretize features into bins
        agg_height_bin = min(agg_height // 20, 9) # 10 bins
        holes_bin = min(holes // 5, 9) # 10 bins
        bumpiness_bin = min(bumpiness // 10, 9) # 10 bins

        return (agg_height_bin, holes_bin, bumpiness_bin)
