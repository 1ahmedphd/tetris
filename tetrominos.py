import pygame
class Tetromino:
    SHAPES = {
        'I': [[1, 1, 1, 1]],
        'O': [[1, 1],
              [1, 1]],
        'T': [[0, 1, 0],
              [1, 1, 1]],
        'S': [[0, 1, 1],
              [1, 1, 0]],
        'Z': [[1, 1, 0],
              [0, 1, 1]],
        'J': [[1, 0, 0],
              [1, 1, 1]],
        'L': [[0, 0, 1],
              [1, 1, 1]],
    }

    def __init__(self, shape_type):
        self.shape = self.SHAPES[shape_type]
        self.shape_type = shape_type
        # rotation state (0-3) matches number of 90deg clockwise rotations applied
        self.rotation = 0
        # (x, y) position on the grid. store as integers to avoid float-indexing errors
        self.position = (0, 0)
    def rotate(self):
        # rotate shape 90 degrees clockwise and update rotation state
        self.shape = [list(row) for row in zip(*self.shape[::-1])]
        self.rotation = (self.rotation + 1) % 4
    def get_cells(self):
        cells = []
        for y, row in enumerate(self.shape):
            for x, cell in enumerate(row):
                if cell:
                    cells.append((self.position[0] + x, self.position[1] + y))
        return cells
    def set_position(self, x, y):
        # ensure we keep integer grid-aligned positions
        self.position = (int(x), int(y))
    def reset_rotation(self):
        # rotate forward until rotation state is 0 (same as original orientation)
        # compute how many 90-degree clockwise rotations are needed to return to 0
        times = (-self.rotation) % 4
        for _ in range(times):
            self.rotate()
    def draw(self, surface, cell_size, offset=(0, 0)):
        for y, row in enumerate(self.shape):
            for x, cell in enumerate(row):
                if cell:
                    rect = pygame.Rect(
                        offset[0] + (self.position[0] + x) * cell_size,
                        offset[1] + (self.position[1] + y) * cell_size,
                        cell_size,
                        cell_size
                    )
                    pygame.draw.rect(surface, (255, 255, 255), rect)
                    pygame.draw.rect(surface, (0, 0, 0), rect, 1)
    def move(self, dx, dy):
        self.position = (self.position[0] + dx, self.position[1] + dy)
    def get_bounding_box(self):
        min_x = min_y = float('inf')
        max_x = max_y = float('-inf')
        for y, row in enumerate(self.shape):
            for x, cell in enumerate(row):
                if cell:
                    min_x = min(min_x, x)
                    max_x = max(max_x, x)
                    min_y = min(min_y, y)
                    max_y = max(max_y, y)
        return (min_x, min_y, max_x - min_x + 1, max_y - min_y + 1)