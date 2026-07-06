import sys
import mlx  # type: ignore[import-untyped]
import os
from mazegen.generator import MazeGenerator
import select


class MazeVisualizer:
    """
    MazeGeneratorインスタンスの迷路生成情報から描画を行うためのクラス
    """

    def __init__(
        self,
        maze_generator: MazeGenerator,
        width: int,
        height: int,
        entry: tuple[int, int],
        exit_: tuple[int, int],
        cell_size: int = 20,
    ):
        """
        MazeVisualizerクラスの初期化

        Args:
            maze_generator (MazeGenerator): MazeGeneratorのインスタンス
            width (int): 迷路の幅（x方向）
            height (int): 迷路の高さ(y方向)
            entry (tuple[int, int]): 迷路の入口(x,y座標)
            exit_ (tuple[int, int]): 迷路の出口(x,y座標)
            cell_size (int, optional): 描画のサイズ(Defaults:20)
        """
        # 迷路の基本情報
        self._maze_gen = maze_generator
        self._walls = maze_generator._walls
        self._solution_path = maze_generator._solution_path
        self._blocked = maze_generator._blocked
        self._cell_size = cell_size
        self._width = width
        self._height = height
        if self._width > 190 or self._height > 100:
            return
        self._entry = entry
        self._exit = exit_

        # 迷路のスタートからゴールの最短経路の表示非表示
        self._show_path = True

        # 迷路の壁の色情報
        self._wall_colors = [0xFFFFFF, 0xFF5555, 0x55FF55, 0x5555FF, 0xFFFF55]
        self._color_index = 0

        # mlxインスタンスの生成
        self._m = mlx.Mlx()

        # OSとの通信窓口となるポインタ。描画システム全体を操るためのポインタ。
        # ※mlx_initという関数は、Python&Cにも存在する。
        # 戻り値としてポインタ（void *）をCでは返し、Python単なる数字（アドレス)として扱う。
        self._ptr = self._m.mlx_init()

        # 迷路を描画する際の情報を初期化
        self._win_w = self._width * self._cell_size
        self._win_h = self._height * self._cell_size

        # 実際に画面への表示先ポインタ。
        # 引数は、ポインタ（void *）/幅/高さ/文字列
        # 戻り値としてポインタ（void *）をCでは返し、Python単なる数字（アドレス)として扱う。
        self._win_ptr = self._m.mlx_new_window(
            self._ptr, self._win_w, self._win_h, "Maze Viewer"
        )

        # C側が「画像」として認識するためのポインタ
        # 引数は、描画システム全体を操るポインタ/幅/高さ
        # 戻り値としてポインタ（void *）をCでは返し、Python単なる数字（アドレス)として扱う。
        self._img_ptr = self._m.mlx_new_image(
            self._ptr, self._win_w, self._win_h
        )

        # その住所(img_ptr)のデータをPythonの配列（buffer）として扱えるように依頼する
        # Python側で'buffer[offset] = color'と書くことは、C側が持っている'img_ptr'の中身を直接書き換える
        # buffer: 実際のピクセルデータが並んでいるメモリ配列
        # bpp: 1ピクセルに何ビット使うか（通常32bit = 4byte）
        # size_line: 画像の横1行分のデータサイズ（バイト単位）
        # endian:「メモリに色データを置くときの並び順」
        self._buffer, self._bpp, self._size_line, self._endian = (
            self._m.mlx_get_data_addr(self._img_ptr)
        )

    def put_pixel(self, x: int, y: int, color: int) -> None:
        """
        ピクセルを書き込む。4番目のバイト（透明度）を255にする

        Args:
            x (int): x座標
            y (int): y座標
            color (int): 色コード(16進数)
        """
        # bppはビット単位→バイトへ変換、横方向はxピクセル（4xバイト）移動
        # size_lineは、1行分のデータサイズ * y座標分移動
        # offset: メモリ上の正確な先頭アドレスへ移動
        if 0 <= x < self._win_w and 0 <= y < self._win_h:
            offset = (y * self._size_line) + (x * (self._bpp // 8))
            # 色の書き込み
            # メモリ（buffer）には 1バイトずつ（青・緑・赤の順）でバラバラにして保存
            self._buffer[offset] = color & 0xFF  # Blue
            self._buffer[offset + 1] = (color >> 8) & 0xFF  # Green
            self._buffer[offset + 2] = (color >> 16) & 0xFF  # Red

            # 【重要】透明度を「不透明(255)」に設定。これがないとLinuxでは見えない。
            if self._bpp == 32:
                self._buffer[offset + 3] = 0xFF

    def draw_solution(self) -> None:
        """正解ルートを線でつないで描画する"""
        if not self._show_path:
            return

        # ルートの色（例：水色 0x00FFFF）
        path_color = 0x00FFFF
        # セルの中心座標のオフセット
        c_half = self._cell_size // 2

        # ルートの各点を順番に線でつなぐ
        for i in range(len(self._solution_path) - 1):
            curr_x, curr_y = self._solution_path[i]
            next_x, next_y = self._solution_path[i + 1]

            # 現在のセルの中心座標
            sx1 = curr_x * self._cell_size + c_half
            sy1 = curr_y * self._cell_size + c_half
            # 次のセルの中心座標
            sx2 = next_x * self._cell_size + c_half
            sy2 = next_y * self._cell_size + c_half

            # 中心同士を線で結ぶ
            self.draw_line(sx1, sy1, sx2, sy2, path_color)

    def draw_maze_to_buffer(self) -> None:
        """バッファに一度だけ迷路を描き込む"""
        # 背景を塗りつぶす (濃いグレー)
        for y in range(self._win_h):
            for x in range(self._win_w):
                self.put_pixel(x, y, 0x222222)

        for y in range(self._height):
            for x in range(self._width):
                x1, y1 = x * self._cell_size, y * self._cell_size
                # インデックス用の-1(cell_size=20,index:0~19,合計20ピクセル描画)
                x2, y2 = x1 + self._cell_size - 1, y1 + self._cell_size - 1

                # 壁を描画
                color = self._wall_colors[self._color_index]
                if "N" in self._walls[y][x]:
                    self.draw_line(x1, y1, x2, y1, color)
                if "W" in self._walls[y][x]:
                    self.draw_line(x1, y1, x1, y2, color)
                if "E" in self._walls[y][x]:
                    self.draw_line(x2, y1, x2, y2, color)
                if "S" in self._walls[y][x]:
                    self.draw_line(x1, y2, x2, y2, color)

        self.draw_solution()
        for coordinate in self._blocked:
            self.draw_rect(coordinate, 0xFFFFFF)  # 42の壁の色を描画
        self.draw_rect(self._entry, 0x00FF00)  # スタート地点の描画
        self.draw_rect(self._exit, 0xFF0000)  # ゴール地点の描画

    def draw_line(
        self, x1: int, y1: int, x2: int, y2: int, color: int
    ) -> None:
        """
        与えられた座標データと色コートを元に"線"を描画する。
        x座標が同一ならy方向に、y座標が同一ならx方向に描画

        Args:
            x1 (int): 描画元のx座標
            y1 (int): 描画元のy座標
            x2 (int): 描画先のx座標
            y2 (int): 描画先のy座標
            color (int): 色コード(16進数)
        """
        if x1 == x2:
            for y in range(min(y1, y2), max(y1, y2) + 1):
                self.put_pixel(x1, y, color)
        elif y1 == y2:
            for x in range(min(x1, x2), max(x1, x2) + 1):
                self.put_pixel(x, y1, color)

    def draw_rect(self, pos: tuple[int, int], color: int) -> None:
        """
        スタート地点とゴール地点のマスを「少しだけ小さめの四角形（塗りつぶし）」で描画する

        Args:
            pos (tuple[int, int]): 座標データ（entry, exit）
            color (int): 色コード(16進数)
        """
        px, py = pos

        # "+ 2" と "- 2" の意味: 2ピクセル分ずつ内側に引っ込める
        for y in range(
            py * self._cell_size + 2, (py + 1) * self._cell_size - 2
        ):
            for x in range(
                px * self._cell_size + 2, (px + 1) * self._cell_size - 2
            ):
                self.put_pixel(x, y, color)

    def check_terminal_input(self) -> None:
        """__
        ターミナルからの入力を非ブロッキングで監視する
        """
        # stdin(標準入力)に読み込み可能なデータがあるか確認(0秒待機)
        if select.select([sys.stdin], [], [], 0)[0]:
            """
            第一引数:「読み込み」を監視したい対象（標準入力）
            →[sys.stdin]

            第二引数: 書き込み監視
            第三引数: 例外監視
            →上記2つは今回は使わないので空

            タイムアウト設定: []
            →[0]で設定、「今この瞬間にデータがなければ即座に帰る」という設定
            """
            line = sys.stdin.readline().strip()
            if line == "1":
                print(">> Re-generating maze...")
                # MazeGeneratorの迷路生成メソッドを呼ぶ
                check: bool = self._maze_gen.run()
                if not check:
                    os._exit(0)
                self._width = self._maze_gen._width
                self._height = self._maze_gen._height
                if self._width > 190 or self._height > 100:
                    print("This maze file is too large")
                    os._exit(0)
                self._entry = self._maze_gen._entry
                self._exit = self._maze_gen._exit
                self._walls = self._maze_gen._walls
                self._solution_path = self._maze_gen._solution_path
                self._blocked = self._maze_gen._blocked
                self._win_w = self._width * self._cell_size
                self._win_h = self._height * self._cell_size
                self._win_ptr = self._m.mlx_new_window(
                    self._ptr, self._win_w, self._win_h, "Maze Viewer"
                )
                self._img_ptr = self._m.mlx_new_image(
                    self._ptr, self._win_w, self._win_h
                )
                self._buffer, self._bpp, self._size_line, self._endian = (
                    self._m.mlx_get_data_addr(self._img_ptr)
                )
                self.draw_maze_to_buffer()
            elif line == "2":
                self._show_path = not self._show_path
                print(f">> Show path: {self._show_path}")
                self.draw_maze_to_buffer()
            elif line == "3":
                self._color_index = \
                    (self._color_index + 1) % len(self._wall_colors)
                print(">> Wall color changed.")
                self.draw_maze_to_buffer()
            elif line == "4":
                print(">> Quitting...")
                os._exit(0)

    def update_window(self, param: None) -> None:
        """
        描画したバッファを画面に反映し、文字を乗せる

        Args:
            param (None): _description_
        """
        self.check_terminal_input()

        # 裏で作ったキャンバスを、表の額縁にガシャンとはめ込む
        self._m.mlx_put_image_to_window(
            self._ptr, self._win_ptr, self._img_ptr, 0, 0
        )

    def run(self) -> None:
        """
        初期化済みのMazeVisualizerインスタンスを描画するメソッド
        MazeVisualizerのメインメソッド
        """

        if self._width > 190 or self._height > 100:
            print("This maze file is too large")
            return
        # 1. 最初に一度だけbufferへ描画しておく
        # self._bufferに対して put_pixel等で色データを書き込む。
        self.draw_maze_to_buffer()

        # 2. 描画イベントを登録。self._bufferに登録したデータの反映
        # loop_hook: 「何もしていない時（アイドル時）」に常に実行され続ける。
        self._m.mlx_loop_hook(self._ptr, self.update_window, None)

        print("1. Re-generate a new maze")
        print("2. Show/Hide path from entry to exit")
        print("3. Rotate maze colors")
        print("4. Quit")
        print("Choice? (1-4):")

        # 3. 指示があるまで描画し続けるループ処理
        """
        mlx_loopを呼び出すと、プログラムは「無限ループ」に入り、下記のことを繰り返し始めます。
        ・画面の維持: ウィンドウが消えないようにOSとやり取りし続ける。
        ・イベントの検知: 「キーボードが押された」「マウスが動いた」という情報をOSから受け取る。
        ・予約された関数の実行: loop_hook(update_window)の定期実行
        """
        self._m.mlx_loop(self._ptr)
