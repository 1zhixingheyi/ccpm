#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery - 完整模块安装配置

智能需求发现和管理系统的完整模块包，包含所有功能组件。
"""

from setuptools import setup, find_packages
from pathlib import Path

# 读取README
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text(encoding='utf-8') if (this_directory / "README.md").exists() else ""

# 读取requirements
requirements = [
    "fastapi>=0.68.0",
    "uvicorn>=0.15.0",
    "aiosqlite>=0.17.0",
    "jinja2>=3.0.0",
    "python-multipart>=0.0.5",
    "pathlib",
]

setup(
    name="requirements-discovery",
    version="1.0.0",
    author="lianghuakaifa_v2开发团队",
    author_email="dev@lianghuakaifa.com",
    description="智能需求发现和管理系统 - 完整版本",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/lianghuakaifa/requirements-discovery",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Software Development :: Libraries :: Python Modules",
        "Topic :: Text Processing :: Linguistic",
        "Topic :: Software Development :: Documentation",
    ],
    python_requires=">=3.8",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=6.0",
            "pytest-asyncio>=0.18.0",
            "black>=21.0.0",
            "isort>=5.0.0",
            "flake8>=3.9.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "requirements-discovery=requirements_discovery.cli:main",
            "reqd=requirements_discovery.cli:main",
        ],
    },
    include_package_data=True,
    package_data={
        "requirements_discovery": [
            "templates/*.html",
            "ui/css/*.css",
            "ui/js/*.js",
            "ui/images/*",
            "docs/*.md",
        ],
    },
    project_urls={
        "Bug Reports": "https://github.com/lianghuakaifa/requirements-discovery/issues",
        "Source": "https://github.com/lianghuakaifa/requirements-discovery",
        "Documentation": "https://requirements-discovery.readthedocs.io/",
    },
)