#!/usr/bin/env python3
"""
俄罗斯方块 (Tetris) - 经典益智游戏
用 Python + Pygame 实现
"""

import pygame
import random
import sys

# ============================================================
# 常量定义
# ============================================================
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 700
BOARD_WIDTH = 10
BOARD_HEIGHT = 20
CELL_SIZE = 30

# 棋盘区域起始坐标
BOARD_X = (SCREEN_WIDTH - BOARD_WIDTH * CELL_SIZE) // 2
BOARD_Y = (SCREEN_HEIGHT - BOARD_HEIGHT * CELL_SIZE) // 2

# 预览区域
PREVIEW_X = BOARD_X + BOARD_WIDTH * CELL_SIZE + 30
PREVIEW_Y = BOARD_Y + 20

# 颜色 (RGB)
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (40, 40, 40)
LIGHT_GRAY = (180, 180, 180)
BORDER_COLOR = (100, 100, 100)

# 方块颜色 (经典配色)
COLORS = {
    'I': (0, 255, 255),    # 青色 Cyan
    'O': (255, 255, 0),    # 黄色 Yellow
    'T': (160, 0, 255),    # 紫色 Purple
    'S': (0, 255, 0),      # 绿色 Green
    'Z': (255, 0, 0),      # 红色 Red
    'J': (0, 100, 255),    # 蓝色 Blue
    'L': (255, 165, 0),    # 橙色 Orange
}

# ============================================================
# 方块形状定义
# ============================================================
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

PIECE_NAMES = list(SHAPES.keys())

# 分数
SCORE_TABLE = {
    1: 100,
    2: 300,
    3: 500,
    4: 800,
}


# ============================================================
# 方块类
# ============================================================
class Piece:
    def __init__(self, name=None):
        if name is None:
            name = random.choice(PIECE_NAMES)
        self.name = name
        self.shape = [row[:] for row in SHAPES[name]]
        self.color = COLORS[name]
        self.rotation = 0

        # 初始位置 (以形状左上角为锚点)
        self.x = BOARD_WIDTH // 2 - len(self.shape[0]) // 2
        self.y = 0

    def get_rotated_shape(self):
        """获取顺时针旋转90度后的形状"""
        rows = len(self.shape)
        cols = len(self.shape[0])
        rotated = [[self.shape[rows - 1 - r][c] for r in range(rows)] for c in range(cols)]
        return rotated

    def rotate(self):
        """顺时针旋转"""
        self.shape = self.get_rotated_shape()
        self.rotation = (self.rotation + 1) % 4

    def undo_rotate(self):
        """逆时针旋转 (回退)"""
        for _ in range(3):
            self.shape = self.get_rotated_shape()
        self.rotation = (self.rotation - 1) % 4


# ============================================================
# 俄罗斯方块游戏主类
# ============================================================
class Tetris:
    def __init__(self):
        self.board = [[0] * BOARD_WIDTH for _ in range(BOARD_HEIGHT)]
        self.current_piece = None
        self.next_piece = None
        self.score = 0
        self.level = 1
        self.lines_cleared = 0
        self.game_over = False
        self.paused = False
        self.drop_timer = 0
        self.drop_interval = 500  # 毫秒
        self.lock_delay = 0
        self.lock_moves = 0
        self.max_lock_moves = 15
        self.soft_dropping = False

        self.spawn_piece()

    def spawn_piece(self):
        """生成新方块"""
        if self.next_piece is None:
            self.next_piece = Piece()

        self.current_piece = self.next_piece
        self.next_piece = Piece()

        # 检查是否游戏结束
        if self.check_collision(self.current_piece.x, self.current_piece.y, self.current_piece.shape):
            self.game_over = True

        self.lock_delay = 0
        self.lock_moves = 0

    def check_collision(self, x, y, shape):
        """检查方块在给定位置是否碰撞"""
        for row_idx, row in enumerate(shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    board_x = x + col_idx
                    board_y = y + row_idx

                    # 超出左右或下边界
                    if board_x < 0 or board_x >= BOARD_WIDTH or board_y >= BOARD_HEIGHT:
                        return True

                    # 与其他方块重叠
                    if board_y >= 0 and self.board[board_y][board_x]:
                        return True

        return False

    def lock_piece(self):
        """锁定当前方块到棋盘"""
        shape = self.current_piece.shape
        for row_idx, row in enumerate(shape):
            for col_idx, cell in enumerate(row):
                if cell:
                    board_x = self.current_piece.x + col_idx
                    board_y = self.current_piece.y + row_idx
                    if 0 <= board_y < BOARD_HEIGHT and 0 <= board_x < BOARD_WIDTH:
                        self.board[board_y][board_x] = self.current_piece.name

        self.clear_lines()
        self.spawn_piece()

    def clear_lines(self):
        """消除满行并更新分数"""
        lines_cleared = 0
        new_board = []
        for row in self.board:
            if all(cell != 0 for cell in row):
                lines_cleared += 1
            else:
                new_board.append(row)

        # 顶部补空行
        for _ in range(lines_cleared):
            new_board.insert(0, [0] * BOARD_WIDTH)

        self.board = new_board

        if lines_cleared > 0:
            self.lines_cleared += lines_cleared
            points = SCORE_TABLE.get(lines_cleared, 0)
            # 软降奖励
            if self.soft_dropping:
                points = int(points * 1.5)
            self.score += points * self.level

            # 升级 (每清除10行升1级)
            new_level = self.lines_cleared // 10 + 1
            if new_level > self.level:
                self.level = new_level
                self.drop_interval = max(100, 500 - (self.level - 1) * 40)

    def move(self, dx, dy):
        """移动当前方块，成功返回 True"""
        if self.current_piece is None:
            return False
        if not self.check_collision(
            self.current_piece.x + dx,
            self.current_piece.y + dy,
            self.current_piece.shape
        ):
            self.current_piece.x += dx
            self.current_piece.y += dy
            self.lock_moves = 0
            return True
        return False

    def rotate_piece(self):
        """旋转当前方块"""
        if self.current_piece is None:
            return

        # 保存当前状态
        old_shape = self.current_piece.shape
        old_x = self.current_piece.x
        old_y = self.current_piece.y

        self.current_piece.rotate()

        # 踢墙检查 (Wall Kick)
        kicks = [
            (0, 0), (-1, 0), (1, 0), (0, -1),
            (-1, -1), (1, -1), (-2, 0), (2, 0)
        ]
        for kick_x, kick_y in kicks:
            if not self.check_collision(
                self.current_piece.x + kick_x,
                self.current_piece.y + kick_y,
                self.current_piece.shape
            ):
                self.current_piece.x += kick_x
                self.current_piece.y += kick_y
                self.lock_moves = 0
                return

        # 回退
        self.current_piece.shape = old_shape
        self.current_piece.x = old_x
        self.current_piece.y = old_y
        self.current_piece.rotation = (self.current_piece.rotation - 1) % 4

    def drop_hard(self):
        """硬降 - 直接落底"""
        if self.current_piece is None:
            return
        while not self.check_collision(
            self.current_piece.x,
            self.current_piece.y + 1,
            self.current_piece.shape
        ):
            self.current_piece.y += 1
        self.lock_piece()

    def get_ghost_y(self):
        """获取幽灵方块 (投影) 的 Y 坐标"""
        ghost_y = self.current_piece.y
        while not self.check_collision(
            self.current_piece.x,
            ghost_y + 1,
            self.current_piece.shape
        ):
            ghost_y += 1
        return ghost_y

    def update(self, dt):
        """每帧更新"""
        if self.game_over or self.paused or self.current_piece is None:
            return

        self.drop_timer += dt

        # 自动下落
        if self.drop_timer >= self.drop_interval:
            self.drop_timer = 0
            if not self.move(0, 1):
                # 无法下落，增加锁定计时
                self.lock_delay += self.drop_interval
                if self.lock_delay >= 500:
                    self.lock_piece()
        else:
            # 如果方块已碰到底部
            if self.check_collision(
                self.current_piece.x,
                self.current_piece.y + 1,
                self.current_piece.shape
            ):
                self.lock_delay += dt
                if self.lock_delay >= 500:
                    self.lock_piece()
            else:
                self.lock_delay = 0


# ============================================================
# 渲染工具函数
# ============================================================
def draw_cell(surface, x, y, color, ghost=False):
    """绘制一个方块格子"""
    rect = pygame.Rect(x, y, CELL_SIZE, CELL_SIZE)
    if ghost:
        # 幽灵方块：空心边框
        pygame.draw.rect(surface, color, rect, 2)
    else:
        # 实心方块 + 高光 + 阴影效果
        pygame.draw.rect(surface, color, rect)

        # 高光 (左上)
        lighter = tuple(min(255, c + 60) for c in color)
        highlight_rect = pygame.Rect(x + 2, y + 2, CELL_SIZE - 4, 4)
        pygame.draw.rect(surface, lighter, highlight_rect)
        highlight_rect2 = pygame.Rect(x + 2, y + 2, 4, CELL_SIZE - 4)
        pygame.draw.rect(surface, lighter, highlight_rect2)

        # 阴影 (右下)
        darker = tuple(max(0, c - 60) for c in color)
        shadow_rect = pygame.Rect(x + 2, y + CELL_SIZE - 6, CELL_SIZE - 4, 4)
        pygame.draw.rect(surface, darker, shadow_rect)
        shadow_rect2 = pygame.Rect(x + CELL_SIZE - 6, y + 2, 4, CELL_SIZE - 4)
        pygame.draw.rect(surface, darker, shadow_rect2)

        # 边框
        pygame.draw.rect(surface, tuple(max(0, c - 30) for c in color), rect, 1)


def draw_board(surface, board):
    """绘制整个棋盘"""
    for row in range(BOARD_HEIGHT):
        for col in range(BOARD_WIDTH):
            cell = board[row][col]
            x = BOARD_X + col * CELL_SIZE
            y = BOARD_Y + row * CELL_SIZE

            if cell:
                draw_cell(surface, x, y, COLORS[cell])
            else:
                # 绘制网格线
                pygame.draw.rect(surface, DARK_GRAY, (x, y, CELL_SIZE, CELL_SIZE), 1)


def draw_piece_preview(surface, piece, x, y):
    """在指定位置绘制方块预览"""
    if piece is None:
        return
    shape = piece.shape
    for row_idx, row in enumerate(shape):
        for col_idx, cell in enumerate(row):
            if cell:
                px = x + col_idx * CELL_SIZE
                py = y + row_idx * CELL_SIZE
                draw_cell(surface, px, py, piece.color)


# ============================================================
# 主游戏循环
# ============================================================
def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("俄罗斯方块 Tetris")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("simhei", 22, bold=True)
    font_large = pygame.font.SysFont("simhei", 48, bold=True)
    font_medium = pygame.font.SysFont("simhei", 28, bold=True)

    game = Tetris()
    running = True
    pause_cooldown = 0

    def draw_text(text, font_obj, color, x, y, center=True):
        img = font_obj.render(text, True, color)
        rect = img.get_rect()
        if center:
            rect.center = (x, y)
        else:
            rect.topleft = (x, y)
        screen.blit(img, rect)
        return rect

    def draw_sidebar():
        """绘制侧边信息"""
        # 下一个方块
        draw_text("下一个", font, WHITE, PREVIEW_X + 60, PREVIEW_Y - 40)
        draw_piece_preview(screen, game.next_piece, PREVIEW_X + 10, PREVIEW_Y)

        # 分数
        info_x = BOARD_X - 170
        info_y = BOARD_Y + 20

        draw_text(f"分数: {game.score}", font, WHITE, info_x + 80, info_y, center=False)
        draw_text(f"等级: {game.level}", font, WHITE, info_x + 80, info_y + 40, center=False)
        draw_text(f"行数: {game.lines_cleared}", font, WHITE, info_x + 80, info_y + 80, center=False)

        # 操作提示
        controls_y = BOARD_Y + 300
        controls = [
            "← →  移动",
            "↑  旋转",
            "↓  加速下落",
            "空格  直接落底",
            "P  暂停",
            "R  重新开始",
        ]
        draw_text("操作说明", font, LIGHT_GRAY, info_x + 80, controls_y, center=False)
        for i, ctrl in enumerate(controls):
            draw_text(ctrl, font, GRAY, info_x + 80, controls_y + 30 + i * 25, center=False)

    # 主循环
    while running:
        dt = clock.get_time()

        # --- 事件处理 ---
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False

                elif event.key == pygame.K_r and game.game_over:
                    game = Tetris()

                elif event.key == pygame.K_p:
                    if pause_cooldown <= 0:
                        game.paused = not game.paused
                        pause_cooldown = 300

                elif not game.game_over and not game.paused:
                    if event.key == pygame.K_LEFT:
                        game.move(-1, 0)
                    elif event.key == pygame.K_RIGHT:
                        game.move(1, 0)
                    elif event.key == pygame.K_DOWN:
                        game.soft_dropping = True
                        if game.move(0, 1):
                            game.score += 1  # 软降奖励
                    elif event.key == pygame.K_UP:
                        game.rotate_piece()
                    elif event.key == pygame.K_SPACE:
                        game.drop_hard()

            if event.type == pygame.KEYUP:
                if event.key == pygame.K_DOWN:
                    game.soft_dropping = False

        # 冷却
        if pause_cooldown > 0:
            pause_cooldown -= dt

        # --- 更新 ---
        if not game.game_over and not game.paused:
            game.update(dt)

        # --- 渲染 ---
        screen.fill(BLACK)

        # 绘制棋盘背景
        board_rect = pygame.Rect(
            BOARD_X - 2, BOARD_Y - 2,
            BOARD_WIDTH * CELL_SIZE + 4,
            BOARD_HEIGHT * CELL_SIZE + 4
        )
        pygame.draw.rect(screen, DARK_GRAY, board_rect)
        pygame.draw.rect(screen, BORDER_COLOR, board_rect, 2)

        # 绘制棋盘方块
        draw_board(screen, game.board)

        # 绘制当前方块和幽灵方块
        if game.current_piece and not game.game_over:
            # 幽灵方块
            ghost_y = game.get_ghost_y()
            shape = game.current_piece.shape
            for row_idx, row in enumerate(shape):
                for col_idx, cell in enumerate(row):
                    if cell:
                        gx = BOARD_X + (game.current_piece.x + col_idx) * CELL_SIZE
                        gy = BOARD_Y + (ghost_y + row_idx) * CELL_SIZE
                        draw_cell(screen, gx, gy, game.current_piece.color, ghost=True)

            # 当前方块
            for row_idx, row in enumerate(shape):
                for col_idx, cell in enumerate(row):
                    if cell:
                        px = BOARD_X + (game.current_piece.x + col_idx) * CELL_SIZE
                        py = BOARD_Y + (game.current_piece.y + row_idx) * CELL_SIZE
                        draw_cell(screen, px, py, game.current_piece.color)

        # 绘制侧边栏
        draw_sidebar()

        # 绘制暂停提示
        if game.paused:
            s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            s.fill((0, 0, 0, 128))
            screen.blit(s, (0, 0))
            draw_text("暂停", font_large, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)

        # 绘制游戏结束
        if game.game_over:
            s = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            s.fill((0, 0, 0, 180))
            screen.blit(s, (0, 0))
            draw_text("游戏结束", font_large, (255, 50, 50), SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30)
            draw_text(f"最终分数: {game.score}", font, WHITE, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 30)
            draw_text("按 R 重新开始", font, LIGHT_GRAY, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 + 70)

        # 帧率
        fps_text = font.render(f"FPS: {int(clock.get_fps())}", True, GRAY)
        screen.blit(fps_text, (10, 10))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    # 检查 pygame 是否安装
    try:
        import pygame
    except ImportError:
        print("错误: 需要安装 pygame 库")
        print("请运行: pip install pygame")
        sys.exit(1)

    main()
