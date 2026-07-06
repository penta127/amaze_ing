from random import randint, choice, seed
from typing import Optional
from collections import deque
import os


class MazeGenerator:
    """
    設定ファイルから迷路を生成して、テキストファイルへ出力をするクラス

    config.txtを読み込んで、迷路の壁情報を生成し、入口から出口までの経路を探索して、
    迷路データと解経路を出力ファイルへ書き出す。
    """
    def __init__(self, name: str) -> None:
        """MazeGeneratorを初期化する。

        Args:
            name (str): 設定ファイルのパス。
        """
        self._filename = name
        self._blocked: set[tuple[int, int]] = set()

    def read_txt(self) -> Optional[dict[str, str]]:
        """
        設定ファイル（ex. config.txt)を読み込んで、KEY=VALUEの
        形式にして、辞書化して返す。

        また、必須キー（WIDTH, HEIGHT, ENTRY, EXIT, OUTPUT_FILE, PERFECT）が、
        揃っているかを検査する。

        Returns:
            Optional[dict[str, str]]
                ：成功した場合は、設定値の辞書
                 形式不正や読み込み失敗の場合はNone

        error:
            エラー時は、標準出力にエラーメッセージを表示する。


        """
        # config.txtを読んで表示
        try:
            _, ext = os.path.splitext(self._filename)
            if ext != ".txt":
                print("Error: ", end="")
                print("The argument does not contain a plain text file.")
                return None
            # ファイル読み込み
            with open(self._filename, "r") as file:
                data: dict[str, str] = {}
                # 1行ずつ取り出す。
                for line in file:
                    # 文字列の前後の空白や改行を取る。
                    line_str = line.strip()
                    # 空行なら何もしないでスキップする。
                    if line_str == "":
                        continue
                    # コメントを取る。
                    if line_str.startswith("#"):
                        continue
                    # =という形式になってない場合エラー
                    if "=" not in line_str:
                        print("Error: The file does not contain '='")
                        return None
                    # keyとvalueに分けている。
                    key, value = line_str.split("=", 1)
                    # 前後の空白行等をなくしている。
                    key = key.strip()
                    value = value.strip()
                    # 辞書型にしている。
                    data[key] = value
            required = (
                "WIDTH", "HEIGHT", "ENTRY", "EXIT", "OUTPUT_FILE", "PERFECT"
            )
            # 足りない場合のエラー表示
            missing = [k for k in required if k not in data]
            if missing:
                print("Error: The file does not contain " + ", ".join(missing))
                return None
            if data["OUTPUT_FILE"] == self._filename:
                print(f"Error: {data['OUTPUT_FILE']} ", end="")
                print("is the same name as the configuration file")
                return None
        except (FileNotFoundError, PermissionError) as e:
            print(f"Error: {e}")
            return None
        return data

    # 迷路を作る時の型に変更int str等
    def make_config(self, data: dict[str, str]) -> None:
        """
        辞書の文字列を検証し、迷路生成に使える型も変換する。

        WIDTH/HEIGHT -> int
        ENTRY/EXIT -> (x, y)のタプル
        PERFECT -> bool

        そして、ENTRYとEXITが迷路の範囲内にあるか、
        入口と出口が同じ座標ではないか、
        PERFECTがTrue or Falseかを判定していおり、それ以外の場合エラー

        Args:
            data (dict[str, str]): read_text()で得られる設定辞書（値は文字列）

        Raises:
            ValueError: 数値変換に失敗した場合、値が不正（負の数、範囲外、形式不備など）な場合
        """
        width = int(data["WIDTH"])
        if width < 1:
            raise ValueError(
                f"Invalid width value: {width}\nPlease specify positive value"
            )

        height = int(data["HEIGHT"])

        if height < 1:
            raise ValueError(
                f"Invalid height value: \
{height}\nPlease specify positive value"
            )

        entry_x, entry_y = data["ENTRY"].split(",", 1)
        entry = (int(entry_x.strip()), int(entry_y.strip()))
        for value in entry:
            if value < 0:
                raise ValueError(
                    f"Invalid entry value: \
{value}\nPlease specify positive value"
                )

        exit_x, exit_y = data["EXIT"].split(",", 1)
        exit_ = (int(exit_x.strip()), int(exit_y.strip()))
        for value in exit_:
            if value < 0:
                raise ValueError(
                    f"Invalid exit value: \
{value}\nPlease specify positive value"
                )

        if entry[0] > width - 1 or exit_[0] > width - 1:
            raise ValueError(
                f"Invalid width value: Please specify less than {width}"
            )

        if entry[1] > height - 1 or exit_[1] > height - 1:
            raise ValueError(
                f"Invalid height value: Please specify less than {height}"
            )

        if entry == exit_:
            raise ValueError(
                f"Invalid entry and exit: same value {entry} & {exit_}"
            )

        output_file = data["OUTPUT_FILE"]
        _, ext = os.path.splitext(output_file)
        if ext != ".txt":
            raise ValueError("The OUTPUT_FILE is not a plain text file.")

        try:
            with open(output_file, "w") as f:
                f.write("")
        except IsADirectoryError:
            raise IsADirectoryError(f"Is a directory: {output_file}")
        # 前後無くして、小文字にしている。
        per = data["PERFECT"].strip().lower()
        if per == "true":
            perfect = True
        elif per == "false":
            perfect = False
        else:
            raise ValueError(
                f"Invalid PERFECT value: '{per}'\nPlease specify true or false"
            )
        try:
            seed = int(data["SEED"])
        except KeyError:
            seed = randint(0, 100)
        self._width = width
        self._height = height
        self._entry = entry
        self._exit = exit_
        self._output_file = output_file
        self._perfect = perfect
        self._seed = seed
        self._maze_config = {
            "width": width,
            "height": height,
            "entry": entry,
            "exit": exit_,
            "output_file": output_file,
            "perfect": perfect,
            "seed": seed
        }

    # 迷路の壁の作成
    def make_walls(self) -> None:
        """
        height * widthの範囲の全セルの四方全てが壁ありの二次元リストを作成する。

        self._walls：(height * width)の二次元リストとして生成。
        """
        self._walls = [
            [{"N", "E", "S", "W"} for _ in range(self._width)]
            for _ in range(self._height)
        ]

    # 訪問した地点を記録する関数
    def check_walls(self) -> None:
        """
        訪問済み判定用の二次元配列を初期化している。
        迷路生成（DFS）で使用する訪問フラグを全てFalseで作成する。

        self.check_walls：(height * width)の二次元リストとして生成する。
        """
        self._check_walls = [
            [False for _ in range(self._width)] for _ in range(self._height)
        ]

    # 未訪問のところを探す関数
    def get_unvisited(
        self,
        x: int,
        y: int,
    ) -> list[str]:
        """
        現在地から移動可能な「未訪問」の方向リストを返す。
        範囲外とblocked(42)、訪問済みのセルは除外する。

        Args:
            x (int): 現在値のX座標
            y (int): 現在値のY座標

        Returns:
            list[str]: 移動可能な方向の（"N","E","S","W"）のリスト
        """
        # 方角によって移動する座標
        dire_x_y = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
        # 行ける方角を入れる箱
        can_go = []
        # 全方角を見て、行けるところを探す。
        for dire in dire_x_y:
            # dx dyにN、E等の座標を入れる。
            dx, dy = dire_x_y[dire]
            # next_x next_y今の座標からN,Eとかにズレたやつをみるために
            next_x = x + dx
            next_y = y + dy
            # 座標が0以下だったら行かないように
            if next_x < 0 or next_y < 0:
                continue
            # 座標が縦横以上だったら、その方向をoutに入れないように
            if next_x >= self._width or next_y >= self._height:
                continue
            # 42のロゴのところの防止
            if (next_x, next_y) in self._blocked:
                continue
            # 未訪問であれば、can_goに追加して候補に入れる。
            if self._check_walls[next_y][next_x] is False:
                can_go.append(dire)
        # 行けるところ返す。
        return can_go

    # 壁の破壊
    # walls壁の情報
    # x,y座標
    # direction消したい方角
    def break_wall(self, x: int, y: int, direction: str) -> None:
        """
        指定方向の壁を壊して、隣接するセルの反対側の壁も壊す。

        例）(x, y)の"E"を壊すと、（x+1.y)の"W"も壊す。
        bloceked(42)の所の場合は何もしない。

        Args:
            x (int): 壁を壊すセルのX座標
            y (int): 壁を壊すセルのY座標
            direction (str): 壊す方向（"N","E","S","W"）。
        """
        # 方角によって移動する座標
        dire_x_y = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
        # 反対方向の用意：上の壁を消す場合、その上の地点における下の壁も消さないといけない。
        other = {"N": "S", "E": "W", "S": "N", "W": "E"}

        # N方向移動ならdxに０、dyに-1が入る。
        dx, dy = dire_x_y[direction]
        # 移動先の座標計算
        move_x, move_y = x + dx, y + dy
        # ４２が書かれているところには穴を開けない処理。
        if (x, y) in self._blocked or (move_x, move_y) in self._blocked:
            return

        # 現在いる壁の破壊
        self._walls[y][x].remove(direction)
        # 隣のマスの反対側も消す
        self._walls[move_y][move_x].remove(other[direction])

    def check_maze(self) -> bool:
        """
        迷路の形状が不正になっていないかを簡易チェックする。

        Returns:
            bool: チェックに通ればTrue、うまく行かなかった場合はFalse。
        """
        coordinate = []
        for y in range(self._height):
            horizon = []
            for x in range(self._width):
                horizon.append(self.get_wall_value(self._walls[y][x]))
            coordinate.append(horizon)

        i = 0
        while i < len(coordinate) - 1:
            j = 0
            while j < len(coordinate[i]) - 1:
                if coordinate[i][j] == 0:
                    if i + 1 >= len(coordinate) or i - 1 < 0:
                        break
                    elif j - 1 < 0:
                        continue
                    else:
                        north = coordinate[i - 1][j]
                        east = coordinate[i][j + 1]
                        south = coordinate[i + 1][j]
                        west = coordinate[i][j - 1]
                        if (
                            (north == 1 or north == 0)
                            and (east == 2 or east == 0)
                            and (south == 4 or south == 0)
                            and (west == 8 or west == 0)
                        ):
                            return False
                j += 1
            i += 1

        return True

    def generator_maze(self) -> None:
        """
        迷路を生成する。（DFS法で掘る）

        入口からスタートし、未訪問セルへ壁を壊しながら進む。
        PERFECTがFalseの場合は、追加で壁を壊してループを作る。
        条件が揃えば、中央付近に42模様のblocked領域を配置する。

        self._walls self._check_wallsを更新する。
        self._walls(42)を必要に応じて設定をする。
        """
        # スタートとゴールを決める。
        entry_x, entry_y = self._entry
        exit_x, exit_y = self._exit
        width = self._width
        height = self._height
        seed(self._seed)

        # 42の壁を作る（8＊6以上）の場合(座標を示している)
        if width >= 8 and height >= 6:
            block_42 = [
                {0, 1, 2},
                {2},
                {2, 3, 4},
                {},
                {0, 2, 3, 4},
                {0, 2, 4},
                {0, 1, 2, 4}
            ]

            # どこをやらないかの計算
            place_x = (width - 7) // 2
            place_y = (height - 5) // 2

            # どこをやらないかを_blockedに入れる。座標を
            self._blocked = set()
            for x in range(7):
                for y in block_42[x]:
                    self._blocked.add((place_x + x, place_y + y))

            # entryとexitのところが42のところだったら、書かない。
            if (entry_x, entry_y) in self._blocked \
                    or (exit_x, exit_y) in self._blocked:
                self._blocked = set()
                print("This maze can't display “42” pattern:")
                print("- entry/exit in 42pattern")
            else:
                for blocked_x, blocked_y in self._blocked:
                    self._check_walls[blocked_y][blocked_x] = True
        else:
            self._blocked = set()
            print("This maze can't display “42” pattern:")
            print("- maze size is too small")

        # 最初の場所に行った判定にする。
        self._check_walls[entry_y][entry_x] = True

        # stackは動いたところを入れた箱、最初のやつを入れている。
        stack = [(entry_x, entry_y)]
        # solution_path = []  # 正解ルート保存用

        # 方角(dx,dy)
        dire_x_y = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}

        # 全部掘り終わるまで続ける（stackが空になったら終了）
        while stack:
            # いま居るマス（stackの一番上）
            current_x, current_y = stack[-1]

            # 行ける場所を探す。
            can_go = self.get_unvisited(current_x, current_y)

            # 行ける方向が無い → 行き止まり → 1つ戻る
            if not can_go:
                stack.pop()
                continue

            # 行けるならランダムに1つ選ぶ
            next_go = choice(can_go)
            dx, dy = dire_x_y[next_go]
            next_x = current_x + dx
            next_y = current_y + dy

            # 壁を壊して通れるようにする（現在→次）
            self.break_wall(current_x, current_y, next_go)

            # 次のマスを訪問済みにする
            self._check_walls[next_y][next_x] = True

            # 次のマスへ進む（stackに積む）
            stack.append((next_x, next_y))

        if not self._perfect and self._width > 1 and self._height > 1:
            # 例えば、迷路の面積の10%の壁をランダムに壊す
            extra_breaks = (self._width * self._height) // 10

            for _ in range(extra_breaks):
                # ランダムな座標を選ぶ（外壁は避けるのが安全）
                if self._width > 2:
                    rx = randint(0, self._width - 2)
                else:
                    rx = 0
                if self._height > 2:
                    ry = randint(0, self._height - 2)
                else:
                    ry = 0

                # まだ壁がある方向を探して壊す
                directions = ["E", "S"]  # どこか1, 2方向選ぶだけでループは生まれる
                rd = choice(directions)

                # すでに壁が壊れていないか確認してから壊す
                if rd in self._walls[ry][rx]:
                    self.break_wall(rx, ry, rd)

            if not self.check_maze():
                self.make_walls()
                self.check_walls()
                self.generator_maze()

    def check_solution_path(self) -> None:
        """
        入口から出口までの道順を見つけて保持する。

        幅優先探索（BFS）で迷路を探索して、通れるマスだけをたどって
        entry-exitの経路を一本作成する。

        探索中に'parent'という辞書を作成する。
        parent[(nx, ny)] = (cx, cy, direction)

        (nx, ny)は次に進むマス、(cx, cy)は直前のマス
        directionは(cx, cy)から(nx, ny)へ進んだ方向

        探索が終わったら、出口からparentを使って、直前のマスを順にたどって、
        入口まで戻ることでentry-exitの座標列を復元して、'self._solution_path'に保持する。

        self._solution_pathを更新する。
        """
        width = self._width
        height = self._height
        entry = self._entry
        exit_ = self._exit
        queue = deque([entry])
        visited = {entry}

        parent = {entry: (-1, -1, "")}

        # 方角(dx,dy)
        dire_x_y = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}

        # i = 1
        while queue:
            # いま居るマス（stackの一番上）
            current_x, current_y = queue.popleft()

            if (current_x, current_y) == exit_:
                break

            for direction in dire_x_y:
                dx, dy = dire_x_y[direction]
                next_x = current_x + dx
                next_y = current_y + dy

                if (next_x >= 0 and next_x < width) and (
                    next_y >= 0 and next_y < height
                ):
                    if (
                        direction not in self._walls[current_y][current_x]
                        and (next_x, next_y) not in visited
                    ):
                        visited.add((next_x, next_y))
                        parent[(next_x, next_y)] = (
                            current_x, current_y, direction
                        )
                        queue.append((next_x, next_y))
        solution_path = deque([exit_])
        current = exit_
        while parent[current] != (-1, -1, ""):
            prev_x, prev_y, direction = parent[current]
            solution_path.appendleft((prev_x, prev_y))
            current = (prev_x, prev_y)

        self._solution_path = solution_path

    def get_wall_value(self, wall_set: set[str]) -> int:
        """
        壁集合（N/E/S/W)をビット値（0-15）に変換する。

        N=1, E=2, S=4, W=8として加算する。

        Args:
            wall_set (set[str]): 壁方向の集合（例: {"N","E","S","W"}）。

        Returns:
            int: 壁情報を表す整数（0-15）
        """
        value = 0
        if "N" in wall_set:
            value += 1
        if "E" in wall_set:
            value += 2
        if "S" in wall_set:
            value += 4
        if "W" in wall_set:
            value += 8
        return value

    def get_solution_path(self, path: deque[tuple[int, int]]) -> str:
        """
        座標列（入口ー出口）を方向列（N/E/S/W)に変換する。

        Args:
            path (deque[tuple[int, int]]): 入口から出口までの座標列

        Returns:
            str: 方向を連結した文字列
        """
        directions = []
        for i in range(len(path) - 1):
            curr = path[i]
            nxt = path[i + 1]
            dx = nxt[0] - curr[0]
            dy = nxt[1] - curr[1]

            if dy == 1:
                directions.append("S")
            elif dy == -1:
                directions.append("N")
            elif dx == 1:
                directions.append("E")
            elif dx == -1:
                directions.append("W")
        return "".join(directions)

    def create_maze_file(self) -> None:
        """
        迷路データを出力ファイルへ書き出す。

        各セルのカベ情報を0-15に変換し、16進数1桁（0-F)として行列で出力する。
        その後、空行、入口座標、出口座標、解経路を追記する。

        self._output_fileにファイルを書き出す。
        """
        with open(self._output_file, "w") as f:
            for y in range(self._height):
                for x in range(self._width):
                    value = self.get_wall_value(self._walls[y][x])
                    f.write(str(format(value, "X")))
                    if x == self._width - 1:
                        f.write("\n")
            f.write("\n")
            entry_x, entry_y = self._entry
            exit_x, exit_y = self._exit
            f.write(str(entry_x))
            f.write(",")
            f.write(str(entry_y))
            f.write("\n")
            f.write(str(exit_x))
            f.write(",")
            f.write(str(exit_y))
            f.write("\n")
            str_path = self.get_solution_path(self._solution_path)
            f.write(str_path)

    def run(self) -> bool:
        """
        設定読み込み→迷路生成→解探索→ファイル出力を順に実行する。

        Returns:
            bool:
                全て成功した場合はTrue
                設定不正やファイルエラーなどで失敗した場合はFalse

        出力：
            失敗時は標準出力にエラーメッセージを表示する。

        """
        # 辞書化する。
        data = self.read_txt()
        if data is None:
            return False

        try:
            self.make_config(data)
        except (ValueError, IsADirectoryError) as e:
            print(f"Error: {e}")
            return False

        # 壁を作る。
        self.make_walls()

        # チェックリストの作成
        self.check_walls()

        # 迷路の作成
        self.generator_maze()
        try:
            self.check_solution_path()
        except ValueError as e:
            print(f"Error: {e}")
            return False

        # ファイル生成
        self.create_maze_file()

        return True
