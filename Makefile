# 設定
VENV         = venv
PYTHON       = ./$(VENV)/bin/python3
PIP          = ./$(VENV)/bin/pip
FLAKE8       = ./$(VENV)/bin/flake8
MYPY         = ./$(VENV)/bin/mypy

# ターゲット
MAIN         = a_maze_ing.py
CONFIG       = config.txt

.PHONY: all setup install run debug clean lint lint-strict

all: setup install

# 1. 仮想環境の作成と基本ツールのアップグレード
setup:
	@echo "--- Setting up virtual environment ---"
	test -d $(VENV) || python3 -m venv $(VENV)
	$(PIP) install --upgrade pip setuptools wheel build

# 2. すべてのパッケージをインストール
install: setup
	@echo "--- Installing flake8,mypy and MLX ---"
	$(PIP) install flake8 mypy build
	$(PIP) install ./mlx-2.2-py3-none-any.whl
# $(PIP) install ./dist/mazegen-1.0.0-py3-none-any.whl

# 3. mazegenのwhlファイルを生成
build: setup
	rm -rf dist
	$(PYTHON) -m build

# 4. 実行
run:
	@$(PYTHON) $(MAIN) $(CONFIG)

# 5. デバック
debug:
	@$(PYTHON) -m pdb $(MAIN) $(CONFIG)

# 6. 一時ファイルやキャッシュの削除
clean:
	rm -rf $(VENV)
	rm -rf maze.txt
	rm -rf .mypy_cache
	rm -rf dist *.egg-info
	find . -type d -name "__pycache__" -exec rm -rf {} +

# 7. リンターの実行 (flake8 + mypy)
lint:
	$(FLAKE8) . --exclude=./venv,./mlx_CLXV
	$(MYPY) . --exclude "(venv|mlx_CLXV)" --warn-return-any --warn-unused-ignores --disallow-untyped-defs --check-untyped-defs

# 8. 厳格なリンター実行 (オプション要件)
lint-strict:
	$(FLAKE8) . --exclude=./venv,./mlx_CLXV
	$(MYPY) . --strict --exclude "(venv|mlx_CLXV)"
