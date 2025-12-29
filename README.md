# Tetris AI

This project is a Python-based Tetris game that can be played by a human or by a heuristic-based AI.

## Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/1ahmedphd/tetris.git
    cd tetris
    ```

2.  **Install dependencies:**
    This project requires `pygame` and `numpy`. You can install them using pip:
    ```bash
    pip install pygame numpy
    ```

## Usage

You can run the game in two modes: `human` or `ai`.

### Human Mode

To play the game yourself, run the following command:
```bash
python3 main.py --mode human
```

**Controls:**
-   **Left Arrow:** Move piece left
-   **Right Arrow:** Move piece right
-   **Up Arrow:** Rotate piece
-   **Down Arrow:** Soft drop
-   **Spacebar:** Hard drop
-   **Left Shift:** Hold piece

### AI Mode

To watch the AI play, run the following command:
```bash
python3 main.py --mode ai
```

The AI uses a heuristic-based approach to determine the best move. It simulates every possible placement for the current and held pieces and chooses the move that results in the best score based on a weighted evaluation of:
-   **Holes:** Heavily penalized. A hole is any empty cell with a filled cell above it.
-   **Aggregate Height:** Penalized. The sum of the heights of all columns.
-   **Bumpiness:** Penalized. The sum of the absolute differences in height between adjacent columns.
