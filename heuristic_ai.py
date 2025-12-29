import copy

HEIGHT_WEIGHT = -2
HOLES_WEIGHT = -100
BUMPINESS_WEIGHT = -10
HOLD_BONUS = 5

def _evaluate_move(game, piece, rotation, col):
    sim_game = copy.deepcopy(game)
    sim_piece = copy.deepcopy(piece)
    for _ in range(rotation):
        sim_piece.rotate()

    sim_piece.set_position(col, 0)

    if not sim_game.can_place_piece(sim_piece, sim_piece.position[0], sim_piece.position[1]):
        return float('-inf')

    # Hard drop
    while sim_game.can_place_piece(sim_piece, sim_piece.position[0], sim_piece.position[1] + 1):
        sim_piece.move(0, 1)

    sim_game.lock_piece(sim_piece)

    agg_height, holes, bumpiness = sim_game.get_state_features()
    score = (HEIGHT_WEIGHT * agg_height) + (HOLES_WEIGHT * holes) + (BUMPINESS_WEIGHT * bumpiness)

    return score

def find_best_move(game):
    best_score = float('-inf')
    best_move = (0, 0, False)

    # Check current piece
    for rotation in range(4):
        rotated_piece = copy.deepcopy(game.current_piece)
        for _ in range(rotation):
            rotated_piece.rotate()
        for c in range(game.cols - len(rotated_piece.shape[0]) + 1):
            score = _evaluate_move(game, game.current_piece, rotation, c)
            if score > best_score:
                best_score = score
                best_move = (rotation, c, False)

    # Check held or next piece
    piece_to_check_for_hold = None
    if game.held_piece_type:
        piece_to_check_for_hold = game.spawn_piece_from_shape(game.held_piece_type)
    elif game.peek_next_shapes(1):
        piece_to_check_for_hold = game.spawn_piece_from_shape(game.peek_next_shapes(1)[0])

    if piece_to_check_for_hold:
        for rotation in range(4):
            rotated_held_piece = copy.deepcopy(piece_to_check_for_hold)
            for _ in range(rotation):
                rotated_held_piece.rotate()
            for c in range(game.cols - len(rotated_held_piece.shape[0]) + 1):
                score = _evaluate_move(game, piece_to_check_for_hold, rotation, c) + HOLD_BONUS
                if score > best_score:
                    best_score = score
                    best_move = (rotation, c, True)

    return best_move
