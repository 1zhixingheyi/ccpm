# lianghuakaifa_v2 量化交易系统开发工具集
# 使用 make <command> 执行各种开发任务

.PHONY: help setup clean test lint format docker-build docker-run deploy inventory \
	docs-vnext-validate-nav docs-vnext-inventory docs-vnext-cluster \
	docs-vnext-merge-check docs-vnext-redirect-dryrun docs-vnext-redirect-apply \
	docs-vnext-validate

# 默认目标：显示帮助信息
help:
	@echo "lianghuakaifa_v2 量化交易系统 - 开发命令"
	@echo ""
	@echo "开发环境:"
	@echo "  setup          - 一键搭建开发环境"
	@echo "  clean          - 清理临时文件和缓存"
	@echo "  install        - 安装项目依赖"
	@echo ""
	@echo "代码质量:"
	@echo "  test           - 运行所有测试"
	@echo "  test-unit      - 运行单元测试"
	@echo "  test-integration - 运行集成测试"
	@echo "  lint           - 代码质量检查"
	@echo "  format         - 代码格式化"
	@echo "  type-check     - 类型检查"
	@echo ""
	@echo "服务管理:"
	@echo "  start-dev      - 启动开发模式"
	@echo "  start-prod     - 启动生产模式"
	@echo "  stop           - 停止所有服务"
	@echo "  restart        - 重启服务"
	@echo ""
	@echo "容器化部署:"
	@echo "  docker-build   - 构建Docker镜像"
	@echo "  docker-run     - 运行Docker容器"
	@echo "  docker-compose - Docker Compose部署"
	@echo ""
	@echo "数据库管理:"
	@echo "  init-db        - 初始化数据库"
	@echo "  migrate        - 执行数据库迁移"
	@echo "  backup-db      - 备份数据库"
	@echo ""

# 开发环境搭建
setup:
	@echo "🚀 搭建量化交易系统开发环境..."
	@echo "1. 检查Python版本..."
	@python --version
	@echo "2. 安装Poetry..."
	@pip install poetry
	@echo "3. 安装项目依赖..."
	@poetry install
	@echo "4. 安装开发工具..."
	@poetry run pre-commit install
	@echo "5. 初始化配置文件..."
	@sh -c 'if [ -f .env ]; then echo ".env 已存在，跳过复制"; else cp .env.template .env && echo "已从模板创建 .env"; fi'
	@echo "6. 初始化数据库..."
	@make init-db
	@echo "✅ 开发环境搭建完成!"
	@echo ""
	@echo "下一步："
	@echo "  1. 编辑 .env 文件配置数据库连接"
	@echo "  2. 运行 make start-dev 启动开发服务"

# 清理环境
clean:
	@echo "🧹 清理项目环境..."
	@find . -type f -name "*.pyc" -delete
	@find . -type d -name "__pycache__" -delete
	@find . -type d -name "*.egg-info" -exec rm -rf {} +
	@rm -rf .pytest_cache/
	@rm -rf .coverage
	@rm -rf htmlcov/
	@rm -rf dist/
	@rm -rf build/
	@echo "✅ 清理完成"

# 安装依赖
install:
	@echo "📦 安装项目依赖..."
	@poetry install
	@poetry run pre-commit install

# 测试套件
test:
	@echo "🧪 运行完整测试套件..."
	@poetry run pytest tests/ --cov=. --cov-report=html --cov-report=term-missing -v

test-unit:
	@echo "🧪 运行单元测试..."
	@poetry run pytest tests/unit/ -v

test-integration:
	@echo "🧪 运行集成测试..."
	@poetry run pytest tests/integration/ -v

test-e2e:
	@echo "🧪 运行端到端测试..."
	@poetry run pytest tests/e2e/ -v

# 代码质量检查
lint:
	@echo "🔍 执行代码质量检查..."
	@poetry run flake8 .
	@poetry run pylint **/*.py
	@poetry run bandit -r . -f json -o security-report.json

format:
	@echo "✨ 格式化代码..."
	@poetry run black .
	@poetry run isort .

type-check:
	@echo "🔍 执行类型检查..."
	@poetry run mypy .

# 服务管理
start-dev:
	@echo "🚀 启动开发模式..."
	@export ENVIRONMENT=development && \
	poetry run python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

start-prod:
	@echo "🚀 启动生产模式..."
	@export ENVIRONMENT=production && \
	poetry run gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000

stop:
	@echo "🛑 停止所有服务..."
	@pkill -f "uvicorn\|gunicorn" || true
	@docker-compose down || true

restart: stop start-dev

# Docker相关
docker-build:
	@echo "🐳 构建Docker镜像..."
	@docker build -t lianghuakaifa-v2:latest .

docker-run:
	@echo "🐳 运行Docker容器..."
	@docker run -d --name lianghuakaifa-v2 -p 8000:8000 lianghuakaifa-v2:latest

docker-compose:
	@echo "🐳 Docker Compose部署..."
	@docker-compose up -d

# 数据库管理
init-db:
	@echo "🗄️  初始化数据库..."
	@poetry run python scripts/init_databases.py

migrate:
	@echo "🗄️  执行数据库迁移..."
	@poetry run alembic upgrade head

backup-db:
	@echo "🗄️  备份数据库..."
	@poetry run python scripts/backup_databases.py

# 性能测试
benchmark:
	@echo "⚡ 执行性能基准测试..."
	@poetry run pytest tests/performance/ --benchmark-only

stress-test:
	@echo "💪 执行压力测试..."
	@poetry run locust -f tests/stress/locustfile.py --headless -u 100 -r 10 -t 60s

# 安全检查
security:
	@echo "🔒 执行安全检查..."
	@poetry run bandit -r . -f json -o security-report.json
	@poetry run safety check

# 文档生成
docs:
	@echo "📚 生成API文档..."
	@poetry run python scripts/generate_docs.py

# 文件清单与依赖关系
inventory:
	@echo "📑 生成文件清单与依赖关系..."
	@poetry run python scripts/file_inventory.py --output docs/file_inventory.json --markdown docs/file_inventory.md --graph docs/dependency_graph.dot

# 生产部署
deploy:
	@echo "🚀 部署到生产环境..."
	@echo "请确保已配置生产环境变量"
	@make test
	@make security
	@make docker-build
	@echo "✅ 准备完成，可以部署到生产环境"

# 监控和日志
monitor:
	@echo "📊 启动监控面板..."
	@open http://localhost:3000  # Grafana
	@open http://localhost:9090  # Prometheus

logs:
	@echo "📝 查看应用日志..."
	@docker-compose logs -f app

# 开发工具
dev-shell:
	@echo "💻 进入开发Shell..."
	@poetry shell

jupyter:
	@echo "📊 启动Jupyter Notebook..."
	@poetry run jupyter lab --ip=0.0.0.0 --port=8888 --no-browser

# 数据管理
download-data:
	@echo "📈 下载历史数据..."
	@poetry run python scripts/download_market_data.py

update-data:
	@echo "📈 更新市场数据..."
	@poetry run python scripts/update_market_data.py

# Git相关
git-hooks:
	@echo "🪝 设置Git Hooks..."
	@poetry run pre-commit install
	@poetry run pre-commit install --hook-type commit-msg

commit-check:
	@echo "✅ 提交前检查..."
	@make lint
	@make type-check
	@make test-unit
	@echo "✅ 代码质量检查通过，可以提交"

# 版本管理
version:
	@echo "📝 显示版本信息..."
	@poetry version

bump-patch:
	@poetry version patch
	@git add pyproject.toml
	@git commit -m "bump version to $(poetry version -s)"

# === vNext 文档治理与校验 ===
docs-vnext-validate-nav:
	@echo "🧭 校验 docs_vnext 导航与基础结构..."
	@poetry run python docs_vnext/scripts/docs_validate_nav.py

docs-vnext-inventory:
	@echo "🧾 生成文档清单与分块 (docs/dedup/*)..."
	@poetry run python docs_vnext/scripts/docs_inventory.py

docs-vnext-cluster:
	@echo "🧩 进行相似度聚类与冲突分析..."
	@poetry run python docs_vnext/scripts/docs_cluster.py --text-threshold 0.98

docs-vnext-merge-check:
	@echo "📊 计算旧文档 -> vNext 合并覆盖率..."
	@poetry run python docs_vnext/scripts/docs_merge_check.py --text-threshold 0.98

docs-vnext-redirect-dryrun:
	@echo "🔗 预览跳转插入（仅当覆盖率=100%）..."
	@poetry run python docs_vnext/scripts/docs_redirect_apply.py

docs-vnext-redirect-apply:
	@echo "🔗 应用跳转插入（写入旧文档页首）..."
	@poetry run python docs_vnext/scripts/docs_redirect_apply.py --apply

docs-vnext-validate: docs-vnext-validate-nav docs-vnext-inventory docs-vnext-cluster docs-vnext-merge-check
	@echo "✅ vNext 文档校验完成。可执行 make docs-vnext-redirect-dryrun 预览跳转。"

bump-minor:
	@poetry version minor
	@git add pyproject.toml
	@git commit -m "bump version to $(poetry version -s)"

bump-major:
	@poetry version major
	@git add pyproject.toml
	@git commit -m "bump version to $(poetry version -s)"

# 一键开发流程
quick-start: setup start-dev

# 一键部署流程
quick-deploy: test security docker-build deploy

# AI 助手集成（MetaGPT）
.PHONY: metagpt metagpt-design metagpt-refactor metagpt-feature

metagpt:
	@echo "🤖 运行 MetaGPT 入口（需自行设置 OPENAI_API_KEY/ANTHROPIC_API_KEY）"
	@python MetaGPT/run_metagpt.py --task design --prompt "为 L_STORAGE 统一下载器增加数据质量校验与指标上报，并输出任务拆分与测试要点"

metagpt-design:
	@echo "📘 打开需求分析与产品设计 Playbook"
	@python -c "import webbrowser, pathlib; p=pathlib.Path('MetaGPT/playbooks/product_design.md').resolve().as_uri(); webbrowser.open(p)" || true

metagpt-refactor:
	@echo "📙 打开架构评审与重构 Playbook"
	@python -c "import webbrowser, pathlib; p=pathlib.Path('MetaGPT/playbooks/architecture_refactor.md').resolve().as_uri(); webbrowser.open(p)" || true

metagpt-feature:
	@echo "📗 打开功能交付 Playbook"
	@python -c "import webbrowser, pathlib; p=pathlib.Path('MetaGPT/playbooks/feature_delivery.md').resolve().as_uri(); webbrowser.open(p)" || true
