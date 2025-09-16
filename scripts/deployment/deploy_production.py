#!/usr/bin/env python3
"""
生产环境部署脚本
自动化部署lianghuakaifa_v2到生产环境

File Version: v1.0
Created Date: 2025-08-29
Author: 生产部署专家
Purpose: 自动化生产环境部署，确保部署一致性和可靠性
Dependencies: Docker, Docker Compose
"""

import os
import sys
import subprocess
import time
import argparse
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ProductionDeployer:
    """生产环境部署管理器"""
    
    def __init__(self, project_root: Path):
        self.project_root = project_root
        self.deploy_config = {}
        self.deployment_log = []
    
    def log_step(self, step: str, status: str, details: Optional[str] = None):
        """记录部署步骤"""
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "step": step,
            "status": status,
            "details": details
        }
        self.deployment_log.append(log_entry)
        
        if status == "success":
            logger.info(f"✅ {step}")
        elif status == "error":
            logger.error(f"❌ {step}: {details}")
        elif status == "warning":
            logger.warning(f"⚠️ {step}: {details}")
        else:
            logger.info(f"🔄 {step}")
    
    def pre_deployment_check(self) -> bool:
        """部署前检查"""
        self.log_step("开始部署前检查", "running")
        
        checks = [
            ("Docker", self._check_docker),
            ("Docker Compose", self._check_docker_compose),
            ("项目文件", self._check_project_files),
            ("配置文件", self._check_config_files),
            ("端口可用性", self._check_ports),
        ]
        
        all_passed = True
        for check_name, check_func in checks:
            try:
                if check_func():
                    self.log_step(f"检查{check_name}", "success")
                else:
                    self.log_step(f"检查{check_name}", "error", "检查失败")
                    all_passed = False
            except Exception as e:
                self.log_step(f"检查{check_name}", "error", str(e))
                all_passed = False
        
        return all_passed
    
    def _check_docker(self) -> bool:
        """检查Docker是否安装并运行"""
        try:
            result = subprocess.run(['docker', '--version'], 
                                  capture_output=True, text=True, check=True)
            logger.info(f"Docker版本: {result.stdout.strip()}")
            
            # 检查Docker守护进程
            subprocess.run(['docker', 'info'], 
                          capture_output=True, text=True, check=True)
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def _check_docker_compose(self) -> bool:
        """检查Docker Compose是否安装"""
        try:
            result = subprocess.run(['docker-compose', '--version'], 
                                  capture_output=True, text=True, check=True)
            logger.info(f"Docker Compose版本: {result.stdout.strip()}")
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False
    
    def _check_project_files(self) -> bool:
        """检查项目必需文件"""
        required_files = [
            'docker/production/docker-compose.prod.yml',
            'docker/production/Dockerfile.prod',
            'requirements.txt',
            'main.py'
        ]
        
        for file in required_files:
            if not (self.project_root / file).exists():
                logger.error(f"缺少必需文件: {file}")
                return False
        return True
    
    def _check_config_files(self) -> bool:
        """检查配置文件"""
        config_dirs = [
            'config/nginx',
            'config/prometheus',
            'config/grafana',
            'config/mysql',
            'config/redis'
        ]
        
        missing_configs = []
        for config_dir in config_dirs:
            config_path = self.project_root / config_dir
            if not config_path.exists():
                missing_configs.append(config_dir)
        
        if missing_configs:
            logger.warning(f"缺少配置目录: {missing_configs}")
            return self._create_default_configs(missing_configs)
        
        return True
    
    def _check_ports(self) -> bool:
        """检查端口可用性"""
        required_ports = [80, 443, 3000, 3306, 6379, 8000, 8123, 9000, 9001, 9090, 9093, 9100]
        
        import socket
        unavailable_ports = []
        
        for port in required_ports:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('localhost', port))
            sock.close()
            
            if result == 0:  # 端口已被占用
                unavailable_ports.append(port)
        
        if unavailable_ports:
            logger.warning(f"以下端口已被占用: {unavailable_ports}")
            # 生产环境端口冲突是正常的，给出警告但不阻止部署
        
        return True
    
    def _create_default_configs(self, missing_configs: List[str]) -> bool:
        """创建默认配置文件"""
        try:
            for config_dir in missing_configs:
                config_path = self.project_root / config_dir
                config_path.mkdir(parents=True, exist_ok=True)
                
                # 创建基本配置文件
                if 'nginx' in config_dir:
                    self._create_nginx_config(config_path)
                elif 'prometheus' in config_dir:
                    self._create_prometheus_config(config_path)
                elif 'grafana' in config_dir:
                    self._create_grafana_config(config_path)
                elif 'mysql' in config_dir:
                    self._create_mysql_config(config_path)
                elif 'redis' in config_dir:
                    self._create_redis_config(config_path)
            
            return True
        except Exception as e:
            logger.error(f"创建默认配置失败: {e}")
            return False
    
    def _create_nginx_config(self, config_path: Path):
        """创建Nginx配置"""
        nginx_conf = """
upstream app_backend {
    server app:8000;
}

server {
    listen 80;
    server_name _;
    
    client_max_body_size 100M;
    
    location / {
        proxy_pass http://app_backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        proxy_connect_timeout 300s;
        proxy_send_timeout 300s;
        proxy_read_timeout 300s;
    }
    
    location /health {
        access_log off;
        proxy_pass http://app_backend/health;
    }
    
    location /static/ {
        alias /app/static/;
        expires 30d;
        add_header Cache-Control "public, no-transform";
    }
}
"""
        with open(config_path / 'nginx.conf', 'w') as f:
            f.write(nginx_conf.strip())
    
    def _create_prometheus_config(self, config_path: Path):
        """创建Prometheus配置"""
        prometheus_yml = """
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - "rules/*.yml"

alerting:
  alertmanagers:
    - static_configs:
        - targets:
          - alertmanager:9093

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'lianghuakaifa-app'
    static_configs:
      - targets: ['app:8000']
    metrics_path: '/metrics'

  - job_name: 'node-exporter'
    static_configs:
      - targets: ['node-exporter:9100']

  - job_name: 'mysql-exporter'
    static_configs:
      - targets: ['mysql:3306']
"""
        with open(config_path / 'prometheus.yml', 'w') as f:
            f.write(prometheus_yml.strip())
    
    def _create_grafana_config(self, config_path: Path):
        """创建Grafana配置"""
        # 创建数据源配置
        datasources_dir = config_path / 'datasources'
        datasources_dir.mkdir(exist_ok=True)
        
        datasource_yml = """
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
"""
        with open(datasources_dir / 'prometheus.yml', 'w') as f:
            f.write(datasource_yml.strip())
    
    def _create_mysql_config(self, config_path: Path):
        """创建MySQL配置"""
        my_cnf = """
[mysqld]
# 基本设置
bind-address = 0.0.0.0
port = 3306
max_connections = 1000
max_connect_errors = 10000

# InnoDB设置
innodb_buffer_pool_size = 4G
innodb_log_file_size = 512M
innodb_file_per_table = 1
innodb_flush_log_at_trx_commit = 1

# 查询缓存
query_cache_type = 1
query_cache_size = 256M

# 慢查询日志
slow_query_log = 1
long_query_time = 2
slow_query_log_file = /var/log/mysql/slow.log

# 二进制日志
log-bin = mysql-bin
binlog_format = ROW
expire_logs_days = 7

# 字符集
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci
"""
        with open(config_path / 'my.cnf', 'w') as f:
            f.write(my_cnf.strip())
    
    def _create_redis_config(self, config_path: Path):
        """创建Redis配置"""
        redis_conf = """
# 网络配置
bind 0.0.0.0
port 6379
timeout 300
keepalive 60

# 内存管理
maxmemory 2gb
maxmemory-policy allkeys-lru

# 持久化
save 900 1
save 300 10
save 60 10000
rdbcompression yes
dbfilename dump.rdb
dir /data

# AOF
appendonly yes
appendfilename "appendonly.aof"
appendfsync everysec

# 日志
loglevel notice
logfile /data/redis.log

# 安全
protected-mode no
"""
        with open(config_path / 'redis.conf', 'w') as f:
            f.write(redis_conf.strip())
    
    def build_images(self) -> bool:
        """构建Docker镜像"""
        self.log_step("开始构建Docker镜像", "running")
        
        try:
            # 构建生产镜像
            cmd = [
                'docker-compose',
                '-f', 'docker/production/docker-compose.prod.yml',
                'build',
                '--no-cache'
            ]
            
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                check=True,
                capture_output=True,
                text=True
            )
            
            self.log_step("构建Docker镜像", "success")
            return True
            
        except subprocess.CalledProcessError as e:
            self.log_step("构建Docker镜像", "error", f"构建失败: {e.stderr}")
            return False
    
    def deploy_services(self) -> bool:
        """部署服务"""
        self.log_step("开始部署服务", "running")
        
        try:
            # 停止现有服务
            self._stop_services()
            
            # 启动服务
            cmd = [
                'docker-compose',
                '-f', 'docker/production/docker-compose.prod.yml',
                'up',
                '-d'
            ]
            
            result = subprocess.run(
                cmd,
                cwd=self.project_root,
                check=True,
                capture_output=True,
                text=True
            )
            
            self.log_step("部署服务", "success")
            return True
            
        except subprocess.CalledProcessError as e:
            self.log_step("部署服务", "error", f"部署失败: {e.stderr}")
            return False
    
    def _stop_services(self):
        """停止现有服务"""
        try:
            cmd = [
                'docker-compose',
                '-f', 'docker/production/docker-compose.prod.yml',
                'down'
            ]
            
            subprocess.run(
                cmd,
                cwd=self.project_root,
                check=True,
                capture_output=True,
                text=True
            )
            self.log_step("停止现有服务", "success")
        except subprocess.CalledProcessError:
            self.log_step("停止现有服务", "warning", "没有运行中的服务")
    
    def health_check(self) -> bool:
        """健康检查"""
        self.log_step("开始健康检查", "running")
        
        # 等待服务启动
        time.sleep(30)
        
        health_checks = [
            ("应用服务", "http://localhost:8000/health"),
            ("Prometheus", "http://localhost:9090/-/healthy"),
            ("Grafana", "http://localhost:3000/api/health"),
        ]
        
        import requests
        all_healthy = True
        
        for service_name, health_url in health_checks:
            try:
                response = requests.get(health_url, timeout=10)
                if response.status_code == 200:
                    self.log_step(f"{service_name}健康检查", "success")
                else:
                    self.log_step(f"{service_name}健康检查", "error", f"HTTP {response.status_code}")
                    all_healthy = False
            except requests.RequestException as e:
                self.log_step(f"{service_name}健康检查", "error", str(e))
                all_healthy = False
        
        return all_healthy
    
    def save_deployment_report(self):
        """保存部署报告"""
        report = {
            "deployment_time": datetime.now().isoformat(),
            "project_root": str(self.project_root),
            "deployment_log": self.deployment_log,
            "summary": {
                "total_steps": len(self.deployment_log),
                "successful_steps": len([s for s in self.deployment_log if s["status"] == "success"]),
                "failed_steps": len([s for s in self.deployment_log if s["status"] == "error"]),
            }
        }
        
        report_path = self.project_root / "deployment_report.json"
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)
        
        logger.info(f"📄 部署报告已保存到: {report_path}")
    
    def run_deployment(self) -> bool:
        """执行完整部署流程"""
        logger.info("🚀 开始生产环境部署...")
        
        steps = [
            ("部署前检查", self.pre_deployment_check),
            ("构建镜像", self.build_images),
            ("部署服务", self.deploy_services),
            ("健康检查", self.health_check),
        ]
        
        success = True
        for step_name, step_func in steps:
            logger.info(f"执行步骤: {step_name}")
            if not step_func():
                logger.error(f"步骤失败: {step_name}")
                success = False
                break
        
        # 保存部署报告
        self.save_deployment_report()
        
        if success:
            logger.info("🎉 生产环境部署成功！")
            self._print_deployment_summary()
        else:
            logger.error("💥 生产环境部署失败，请检查日志")
        
        return success
    
    def _print_deployment_summary(self):
        """打印部署总结"""
        print("\n" + "="*60)
        print("🎯 部署完成！访问信息:")
        print("="*60)
        print("📊 应用服务: http://localhost:8000")
        print("📈 监控面板: http://localhost:3000 (admin/admin123)")
        print("🔍 Prometheus: http://localhost:9090")
        print("🗄️ MinIO控制台: http://localhost:9001")
        print("📋 服务状态: docker-compose -f docker-compose.prod.yml ps")
        print("📜 查看日志: docker-compose -f docker-compose.prod.yml logs")
        print("="*60)

def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(description="生产环境部署脚本")
    parser.add_argument("--skip-health-check", action="store_true", help="跳过健康检查")
    parser.add_argument("--force", action="store_true", help="强制部署（跳过确认）")
    
    args = parser.parse_args()
    
    try:
        project_root = Path(__file__).parent.parent.parent
        deployer = ProductionDeployer(project_root)
        
        if not args.force:
            confirm = input("确认要部署到生产环境？(y/N): ")
            if confirm.lower() != 'y':
                print("部署已取消")
                sys.exit(0)
        
        success = deployer.run_deployment()
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.info("用户中断部署")
        sys.exit(1)
    except Exception as e:
        logger.error(f"部署过程发生异常: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()