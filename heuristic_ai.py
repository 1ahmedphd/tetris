import copy

def find_best_move(game):
    best_score = float('-inf')
    best_move = None

    current_piece_shape = game.current_piece.shape_type

    # Check current piece
    for rotation in range(4):
        rotated_piece = copy.deepcopy(game.current_piece)
        for _ in range(rotation):
            rotated_piece.rotate()

        for c in range(game.cols - len(rotated_piece.shape[0]) + 1):
            sim_game = copy.deepcopy(game)
            sim_piece = copy.deepcopy(rotated_piece)
            sim_piece.set_position(c, 0)

            # Hard drop
            while sim_game.can_place_piece(sim_piece, sim_piece.position[0], sim_piece.position[1] + 1):
                sim_piece.move(0, 1)

            sim_game.lock_piece(sim_piece)

            agg_height, holes, bumpiness = sim_game.get_state_features()
            score = -2 * agg_height - 100 * holes - 10 * bumpiness

            if score > best_score:
                best_score = score
                best_move = (rotation, c, False) # Rotation, Column, Use Hold

    # Check held piece
    if game.held_piece_type:
        held_piece_shape = game.held_piece_type
        for rotation in range(4):
            rotated_piece = copy.deepcopy(game.spawn_piece_from_shape(held_piece_shape))
            for _ in range(rotation):
                rotated_piece.rotate()

            for c in range(game.cols - len(rotated_piece.shape[0]) + 1):
                sim_game = copy.deepcopy(game)
                sim_piece = copy.deepcopy(rotated_piece)
                sim_piece.set_position(c, 0)

                # Hard drop
                while sim_game.can_place_piece(sim_piece, sim_piece.position[0], sim_piece.position[1] + 1):
                    sim_piece.move(0, 1)

                sim_game.lock_piece(sim_piece)

                agg_height, holes, bumpiness = sim_game.get_state_features()
                score = -2 * agg_height - 100 * holes - 10 * bumpiness + 5 # Add a small bonus for using the held piece

                if score > best_score:
                    best_score = score
                    best_move = (rotation, c, True) # Rotation, Column, Use Hold

    return best_move
