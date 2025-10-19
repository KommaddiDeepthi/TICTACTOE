import rclpy
from rclpy.node import Node
import random
import sys
import time

# -------------------------------
# Robot setup
# -------------------------------
ROBOT_ID = "dsr01"
ROBOT_MODEL = "m1013"

import DR_init
DR_init.__dsr__id = ROBOT_ID
DR_init.__dsr__model = ROBOT_MODEL


class TicTacToe:
    def __init__(self):
        self.board = [[" " for _ in range(3)] for _ in range(3)]
        self.user_symbol = "X"
        self.robot_symbol = "O"

    def print_board(self):
        print("\nCurrent Board:", flush=True)
        for i, row in enumerate(self.board):
            print(" " + " | ".join(row) + " ", flush=True)
            if i < 2:
                print("---+---+---", flush=True)
        print("", flush=True)

    def check_winner(self, symbol):
        b = self.board
        for i in range(3):
            if all(b[i][j] == symbol for j in range(3)):  # row
                return True
            if all(b[j][i] == symbol for j in range(3)):  # column
                return True
        if all(b[i][i] == symbol for i in range(3)):      # diagonal
            return True
        if all(b[i][2 - i] == symbol for i in range(3)):  # reverse diagonal
            return True
        return False

    def is_full(self):
        return all(cell != " " for row in self.board for cell in row)

    def user_move(self):
        while True:
            try:
                sys.stdout.write("🧍 Enter your move (row col) e.g. '1 3': ")
                sys.stdout.flush()
                line = sys.stdin.readline()
                if not line:
                    print("\nNo input detected. Exiting game.", flush=True)
                    return None
                parts = line.strip().split()
                if len(parts) != 2:
                    print("⚠️  Enter two numbers separated by space.", flush=True)
                    continue
                r, c = map(int, parts)
                if 1 <= r <= 3 and 1 <= c <= 3 and self.board[r - 1][c - 1] == " ":
                    self.board[r - 1][c - 1] = self.user_symbol
                    return (r - 1, c - 1)
                else:
                    print("❌ Invalid move or occupied cell. Try again.", flush=True)
            except ValueError:
                print("⚠️  Enter valid integers between 1 and 3.", flush=True)

    def robot_move(self):
        empty = [(i, j) for i in range(3) for j in range(3) if self.board[i][j] == " "]
        if not empty:
            return None
        move = random.choice(empty)
        self.board[move[0]][move[1]] = self.robot_symbol
        return move


def main(args=None):
    rclpy.init(args=args)
    node = rclpy.create_node("dsr_tictactoe_node", namespace=ROBOT_ID)
    DR_init.__dsr__node = node

    try:
        from DSR_ROBOT2 import (
            movej, movel, move_periodic, move_spiral,
            set_velx, set_accx,
            DR_BASE, DR_TOOL, DR_AXIS_X
        )
    except ImportError as e:
        print(f"Error importing DSR_ROBOT2 : {e}", flush=True)
        rclpy.shutdown()
        return

    node.get_logger().info("✅ DSR_ROBOT2 imported successfully. Starting Tic Tac Toe...")

    # Set motion parameters
    set_velx(30, 20)
    set_accx(60, 40)

    # Ready pose
    JReady = [0, -20, 110, 0, 60, 0]
    movej(JReady, v=20, a=20)

    # -------------------------------
    # Define Tic Tac Toe grid positions
    # (x, y, z, a, b, c)
    # Adjust these values to your table or simulation
    # -------------------------------
    grid_positions = [
        [[300, -200, 200, 180, 0, 180], [300, 0, 200, 180, 0, 180], [300, 200, 200, 180, 0, 180]],
        [[500, -200, 200, 180, 0, 180], [500, 0, 200, 180, 0, 180], [500, 200, 200, 180, 0, 180]],
        [[700, -200, 200, 180, 0, 180], [700, 0, 200, 180, 0, 180], [700, 200, 200, 180, 0, 180]],
    ]

    game = TicTacToe()

    try:
        while True:
            game.print_board()
            print("🧍 Your turn!", flush=True)
            user_rc = game.user_move()
            if user_rc is None:
                break

            game.print_board()
            ur, uc = user_rc
            user_pos = grid_positions[ur][uc]
            print(f"➡️  Doosan marking your position ({ur+1},{uc+1}) at {user_pos}", flush=True)

            # Move safely: lift -> go to target -> down -> mark -> lift -> home
            movel([user_pos[0], user_pos[1], user_pos[2]+100, *user_pos[3:]], v=[60,60], a=[200,200], ref=DR_BASE)
            movel(user_pos, v=[60,60], a=[200,200], ref=DR_BASE)
            movel([user_pos[0], user_pos[1], user_pos[2]+100, *user_pos[3:]], v=[60,60], a=[200,200], ref=DR_BASE)
            movej(JReady, v=40, a=40)

            # Check if user won
            if game.check_winner(game.user_symbol):
                print("🎉 You WIN! Doosan celebrates!", flush=True)
                move_periodic([0,0,0,20,20,0], [0,0,0,2,2,0], 0, 1, ref=DR_TOOL)
                break
            if game.is_full():
                print("🤝 Draw! No more moves.", flush=True)
                break

            print("🤖 Doosan's turn...", flush=True)
            robot_move = game.robot_move()
            if robot_move is None:
                break

            rr, rc = robot_move
            robot_pos = grid_positions[rr][rc]
            print(f"🦾 Doosan marking its position ({rr+1},{rc+1}) at {robot_pos}", flush=True)

            movel([robot_pos[0], robot_pos[1], robot_pos[2]+100, *robot_pos[3:]], v=[60,60], a=[200,200], ref=DR_BASE)
            movel(robot_pos, v=[60,60], a=[200,200], ref=DR_BASE)
            movel([robot_pos[0], robot_pos[1], robot_pos[2]+100, *robot_pos[3:]], v=[60,60], a=[200,200], ref=DR_BASE)
            movej(JReady, v=40, a=40)

            game.print_board()

            if game.check_winner(game.robot_symbol):
                print("🤖 Doosan WINS! Performing victory dance!", flush=True)
                move_periodic([0,0,0,30,30,0], [0,0,0,1,1,0], 0, 1, ref=DR_TOOL)
                move_spiral(rev=2, rmax=100, lmax=50, v=[300,300], a=[100,100], axis=DR_AXIS_X, ref=DR_TOOL)
                break
            if game.is_full():
                print("🤝 Draw! No more moves.", flush=True)
                break

    except KeyboardInterrupt:
        print("\nInterrupted by user. Exiting...", flush=True)

    finally:
        print("\n🔁 Resetting robot to ready pose...", flush=True)
        movej(JReady, v=20, a=20)
        node.get_logger().info("✅ Game over. Shutting down node.")
        rclpy.shutdown()


if __name__ == "__main__":
    main()
