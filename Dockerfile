# 量化交易系统容器化部署
# 基于Python 3.10官方镜像
FROM python:3.10-slim

# 维护者信息
LABEL maintainer="量化交易系统开发团队"
LABEL version="v1.0"
LABEL description="lianghuakaifa_v2 量化交易系统 - 五层架构生产版"

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1
ENV TZ=Asia/Shanghai

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    wget \
    git \
    vim \
    tzdata \
    locales \
    && rm -rf /var/lib/apt/lists/*

# 设置中文环境
RUN sed -i '/zh_CN.UTF-8/s/^# //g' /etc/locale.gen && \
    locale-gen
ENV LANG zh_CN.UTF-8
ENV LANGUAGE zh_CN:zh
ENV LC_ALL zh_CN.UTF-8

# 复制项目文件
COPY requirements.txt .
COPY pyproject.toml .
COPY README.md .

# 安装Python依赖
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建必要目录
RUN mkdir -p /app/logs /app/data /app/backups /app/reports

# 设置权限
RUN chmod +x /app/scripts/*.py 2>/dev/null || true

# 健康检查
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]