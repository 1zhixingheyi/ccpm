# Project Overview

## Purpose
Advanced Quantitative Trading System with Multi-Library Fusion Architecture (lianghuakaifa-v2). This is a comprehensive trading platform with five-layer architecture focusing on requirements discovery, strategy development, and automated trading.

## Tech Stack
- **Framework**: FastAPI, Python 3.9+
- **Async Processing**: asyncio, uvicorn, websockets
- **Data**: pandas, polars, numpy, scipy
- **Database**: PostgreSQL (asyncpg), MySQL (aiomysql), Redis, ClickHouse, MinIO
- **Config**: pydantic, pydantic-settings, python-dotenv
- **Monitoring**: structlog, prometheus-client, opentelemetry
- **Testing**: pytest, pytest-asyncio, pytest-cov
- **Quality**: black, isort, mypy, flake8, bandit

## Architecture - Five Layers
1. **L_UI**: User Interface Layer
2. **L_ADAPTER**: External Integration Adapters  
3. **L_SERVICE**: Business Logic Services (including requirements_engine)
4. **L_STORAGE**: Data Storage and Access
5. **L_GATEWAY**: API Gateway and Communication

## Current Focus
Implementing a multi-source information extraction engine in L_SERVICE/requirements_engine to analyze:
- JSONL conversation records (Claude dialogues)
- Git commit history and branches
- Code comments (TODO, FIXME)
- Project documentation