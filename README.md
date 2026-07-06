*This project has been created as part of the 42 curriculum by tkamizak, koito*

# project : [A-Maze-ing]

## Description

### [プロジェクトの概要/目的]

Pythonで迷路ジェネレータを実装します。このジェネレータは、設定ファイルを受け取り、迷路を生成し、16進数の壁表現を使用してファイルに書き込みます。また、迷路の視覚的な表現を提供し、生成ロジックを後で再利用できるようにコードを整理します。


## Instructions

### [実行に関する具体的な手順]

    1. ターミナル（zsh, bash等）を開き、任意のディレクトリへ、リポジトリをクローンする。

        コマンド: git clone [url] [ディレクトリ名]

    2. makeコマンドを実行し、迷路生成用の仮想環境を用意する。

        コマンド: make install

        ※ 42の環境（Ubuntu等）を想定しており、内部で pip installによりルートディレクトリの .whl ファイルがインストールされます。

    3. 迷路生成用のコマンドを実行し、迷路が生成されるかどうかを確認する。

        コマンド: make run

        ※ 迷路を生成するために必要な設定ファイル名（config.txt）を変更した場合は、Makefileの「Config」を変更する必要があります。

    4. 迷路生成用のデバックコマンドを実行することも可能。

        コマンド: make debug

        n: 次の行へ進む(next) / c: 最後まで進む(continue)

    5. プロジェクトの規約 / フォーマットに則ったコーディングとなっているか確認をする。

        コマンド: make lint

    6. 仮想環境や生成したファイルの削除を実施する。

        コマンド: make clean

        ※ 生成ファイルの削除については、設定ファイル（config.txt）のOUTPUT_FILEに登録してある「maze.txt」を削除するようにしています。

        コマンド: rm -rf maze.txt

### [mazegenパッケージ(whl)ファイルの活用方法について]

    1. パッケージファイルを作成するmakeコマンドを実行する

        コマンド: make build

    2. makefileのinstallコマンド部分にあるコメントアウトの行を元に戻す

        該当箇所: # $(PIP) install ./dist/mazegen-1.0.0-py3-none-any.whl

    3. mazegenのwhlファイルをインストールする。

        コマンド: make install

    4. mazegenディレクトリを1つ上の階層へ移動させる。

        コマンド: mv mazegen ..

    5. 実行する

        コマンド: make run


## Configuration File

迷路の設定はルートディレクトリの config.txt で変更可能です。

    項目 | 説明 | 設定例

    WIDTH  | 迷路の横幅 | 20

    HEIGHT | 迷路の縦幅 | 15

    ENTRY  | 入口の座標 (x,y) | (0,0)

    EXIT   | 出口の座標 (x,y) | (19,14)

    OUTPUT_FILE | 迷路情報を書き出すファイル名 | maze.txt

    PERFECT| ループのない迷路にするか | True

    SEED   | 固定の迷路にするか      | 42


## Technical Choices
迷路生成アルゴリズム: 穴掘り法 (DFS)

本プロジェクトでは、穴掘り法（深さ優先探索）を採用しました。

### 選定理由:

    PERFECT=True 設定に対応するため。

    すべてのセルが連結され、かつループ（閉路）を持たない「完全な迷路」を確実に生成できるため。

    再帰的な構造(while stack)が迷路の「分岐」を表現するのに適しており、実装がシンプルかつ拡張性に優れているため。

### コードの再利用性

    迷路生成用のmazegenディレクトリ（__init__.py, generator.py）と描画用のmazevisディレクトリ（__init__.py, visualizer.py）は、（main.py）から完全に独立しています。

    generator.py 内のクラス（MazeGenerator）は、設定オブジェクトを受け取り、純粋な迷路のデータ構造（2次元配列や16進数データ）のみを返します。


### 使用ツール

    言語: Python 3.13.1

    グラフィック: MinilibX (mlx-2.2-py3)

    管理: Makefile, Flake8

## Resources

### [参照した資料]
- Algoful, MazeDig (maze digging algorithm), https://algoful.com/Archive/Algorithm/MazeDig (accessed 2026-01-26)

- BFS (幅優先探索) 超入門！ 〜 キューを鮮やかに使いこなす 〜, https://qiita.com/drken/items/996d80bcae64649a6580
(accessed 2026-01-21)


### [AI利用に関する情報]

最短経路を探す「幅優先探索」と壁に穴を掘る「深さ優先探索」のアルゴリズムを理解するためにAIを活用しました。

またmlxを用いた描画について、PythonとCがどのように連携しているかを理解するために、提供されているmlx．pyをAIに読み込ませて質問しました。
