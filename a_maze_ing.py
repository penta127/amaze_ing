import sys
from mazegen.generator import MazeGenerator
from mazevis.visualizer import MazeVisualizer
from typing import cast


def arg_check(name: str, len: int) -> bool:
    """
    引数を確認する関数

    Args:
        name (str): ファイルの名前
        len (int): 引数の数

    Returns:
        bool: 引数2ならTrue、それ以外はFalse
    """
    # 引数が間違っているときに、使い方を表示する。
    if len != 2:
        print("Error: The argument does not contain a single file name.")
        print(f"ex)python3 {name} config.txt")
        return False
    return True


def main() -> None:
    """
    main関数
    コマンドラインから受け取った文字列をチェックし、指定されたファイルを読み取り、
    読み取った内容を元に迷路を生成し、最後に描画する関数
    """
    print("\n=== A-Maze-ing ===")
    # 引数が２つかどうかをチェックする。2つでなければreturnする。
    result = arg_check(sys.argv[0], len(sys.argv))
    if result is False:
        return

    # MazeGeneratorインスタンスを生成する。
    maze_generator = MazeGenerator(sys.argv[1])
    # インスタンスのrunメソッドを走らせて、迷路が生成できない場合はreturnする。
    check = maze_generator.run()
    if not check:
        return

    # 迷路の基本情報を取得する。
    maze_config = maze_generator._maze_config
    # MazeVisualizerインスタンスを生成する。
    viz = MazeVisualizer(
        maze_generator,
        cast(int, maze_config["width"]),
        cast(int, maze_config["height"]),
        cast(tuple[int, int], maze_config["entry"]),
        cast(tuple[int, int], maze_config["exit"]),
        20,
    )
    # 迷路を描画する。
    viz.run()


if __name__ == "__main__":
    main()
