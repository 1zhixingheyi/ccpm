#!/bin/bash

# 四层存储架构自动化部署脚本
# File Version: v1.0
# Created Date: 2025-08-28
# Author: Claude-04兼Claude-24
# Purpose: 自动化部署四层存储架构

set -euo pipefail

# ===========================================
# 配置变量
# ===========================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
COMPOSE_FILE="${SCRIPT_DIR}/docker-compose.yml"
ENV_FILE="${SCRIPT_DIR}/.env"

# 颜色输出
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 默认配置
DEFAULT_ENVIRONMENT="development"
DEFAULT_PROFILE="basic"

# ===========================================
# 工具函数
# ===========================================
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

check_prerequisites() {
    log_info "检查部署前置条件..."
    
    # 检查Docker
    if ! command -v docker &> /dev/null; then
        log_error "Docker未安装，请先安装Docker"
        exit 1
    fi
    
    # 检查Docker Compose
    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Compose未安装，请先安装Docker Compose"
        exit 1
    fi
    
    # 检查Docker服务状态
    if ! docker info &> /dev/null; then
        log_error "Docker服务未运行，请启动Docker服务"
        exit 1
    fi
    
    # 检查可用磁盘空间(至少需要10GB)
    AVAILABLE_SPACE=$(df "${SCRIPT_DIR}" | awk 'NR==2 {print $4}')
    if [ "${AVAILABLE_SPACE}" -lt 10485760 ]; then  # 10GB in KB
        log_warn "可用磁盘空间不足10GB，建议清理磁盘空间"
    fi
    
    log_success "前置条件检查通过"
}

create_env_file() {
    local environment=$1
    log_info "创建环境配置文件: ${ENV_FILE}"
    
    cat > "${ENV_FILE}" << EOF
# 四层存储架构环境配置
# Environment: ${environment}
# Generated: $(date)

# ===========================================
# 基础配置
# ===========================================
COMPOSE_PROJECT_NAME=lianghua-storage
ENVIRONMENT=${environment}

# ===========================================
# HOT存储层 - Redis
# ===========================================
REDIS_PORT=6379
REDIS_PASSWORD=
REDIS_SENTINEL_PORT=26379

# ===========================================
# WARM存储层 - ClickHouse
# ===========================================
CLICKHOUSE_HTTP_PORT=8123
CLICKHOUSE_TCP_PORT=9000
CLICKHOUSE_DB=lianghua_clickhouse
CLICKHOUSE_USER=default
CLICKHOUSE_PASSWORD=860721

# ===========================================
# COOL存储层 - MySQL
# ===========================================
MYSQL_PORT=3306
MYSQL_ROOT_PASSWORD=860721
MYSQL_DATABASE=lianghua_mysql
MYSQL_USER=lianghua
MYSQL_PASSWORD=860721
MYSQL_SLAVE_PORT=3307
MYSQL_REPLICATION_USER=replica
MYSQL_REPLICATION_PASSWORD=860721

# ===========================================
# COLD存储层 - MinIO
# ===========================================
MINIO_API_PORT=9000
MINIO_CONSOLE_PORT=9001
MINIO_ROOT_USER=lianghua_minio
MINIO_ROOT_PASSWORD=liuyan860721
MINIO_BROWSER_REDIRECT_URL=http://localhost:9001
MINIO_API_PORT_2=9002
MINIO_CONSOLE_PORT_2=9003

# ===========================================
# 监控配置
# ===========================================
GRAFANA_PORT=3000
GRAFANA_ADMIN_USER=admin
GRAFANA_ADMIN_PASSWORD=admin123
PROMETHEUS_PORT=9090

EOF

    # 根据环境调整配置
    if [ "${environment}" = "production" ]; then
        log_info "应用生产环境配置..."
        sed -i 's/REDIS_PASSWORD=/REDIS_PASSWORD=prod_redis_pwd_$(openssl rand -hex 16)/g' "${ENV_FILE}"
        sed -i 's/MYSQL_ROOT_PASSWORD=860721/MYSQL_ROOT_PASSWORD=$(openssl rand -hex 16)/g' "${ENV_FILE}"
        sed -i 's/CLICKHOUSE_PASSWORD=860721/CLICKHOUSE_PASSWORD=$(openssl rand -hex 16)/g' "${ENV_FILE}"
        sed -i 's/MINIO_ROOT_PASSWORD=liuyan860721/MINIO_ROOT_PASSWORD=$(openssl rand -hex 16)/g' "${ENV_FILE}"
        sed -i 's/GRAFANA_ADMIN_PASSWORD=admin123/GRAFANA_ADMIN_PASSWORD=$(openssl rand -hex 16)/g' "${ENV_FILE}"
    elif [ "${environment}" = "testing" ]; then
        log_info "应用测试环境配置..."
        # 测试环境使用不同的端口避免冲突
        sed -i 's/REDIS_PORT=6379/REDIS_PORT=16379/g' "${ENV_FILE}"
        sed -i 's/CLICKHOUSE_HTTP_PORT=8123/CLICKHOUSE_HTTP_PORT=18123/g' "${ENV_FILE}"
        sed -i 's/CLICKHOUSE_TCP_PORT=9000/CLICKHOUSE_TCP_PORT=19000/g' "${ENV_FILE}"
        sed -i 's/MYSQL_PORT=3306/MYSQL_PORT=13306/g' "${ENV_FILE}"
        sed -i 's/MINIO_API_PORT=9000/MINIO_API_PORT=19001/g' "${ENV_FILE}"
        sed -i 's/MINIO_CONSOLE_PORT=9001/MINIO_CONSOLE_PORT=19002/g' "${ENV_FILE}"
    fi
    
    log_success "环境配置文件创建完成"
}

create_config_files() {
    log_info "创建配置文件..."
    
    # 创建配置目录
    mkdir -p "${SCRIPT_DIR}/config"
    
    # Redis配置
    cat > "${SCRIPT_DIR}/config/redis.conf" << 'EOF'
# Redis配置文件
bind 0.0.0.0
protected-mode no
port 6379
tcp-backlog 511
timeout 0
tcp-keepalive 300

# 内存配置
maxmemory 1gb
maxmemory-policy allkeys-lru

# 持久化配置
save 900 1
save 300 10
save 60 10000
rdbcompression yes
rdbchecksum yes

# 日志配置
loglevel notice
logfile ""

# 客户端配置
maxclients 10000
EOF

    # MySQL配置
    mkdir -p "${SCRIPT_DIR}/config/mysql"
    cat > "${SCRIPT_DIR}/config/mysql/my.cnf" << 'EOF'
[mysqld]
# 基础配置
default-authentication-plugin=mysql_native_password
character-set-server=utf8mb4
collation-server=utf8mb4_unicode_ci

# 连接配置
max_connections=1000
max_connect_errors=1000

# 缓存配置
innodb_buffer_pool_size=1G
query_cache_type=1
query_cache_size=128M

# 日志配置
innodb_log_file_size=256M
slow_query_log=1
slow_query_log_file=/var/log/mysql/slow.log
long_query_time=2

# 性能配置
innodb_flush_log_at_trx_commit=2
sync_binlog=0
EOF

    # ClickHouse配置
    mkdir -p "${SCRIPT_DIR}/config/clickhouse"
    cat > "${SCRIPT_DIR}/config/clickhouse/config.xml" << 'EOF'
<?xml version="1.0"?>
<clickhouse>
    <logger>
        <level>information</level>
        <console>1</console>
    </logger>
    
    <http_port>8123</http_port>
    <tcp_port>9000</tcp_port>
    
    <listen_host>::</listen_host>
    
    <max_connections>1000</max_connections>
    <keep_alive_timeout>3</keep_alive_timeout>
    <max_concurrent_queries>100</max_concurrent_queries>
    <max_memory_usage>10000000000</max_memory_usage>
    
    <profiles>
        <default>
            <max_memory_usage>10000000000</max_memory_usage>
            <use_uncompressed_cache>0</use_uncompressed_cache>
            <load_balancing>random</load_balancing>
        </default>
    </profiles>
    
    <users>
        <default>
            <password></password>
            <networks incl="networks" replace="replace">
                <ip>::/0</ip>
            </networks>
            <profile>default</profile>
            <quota>default</quota>
        </default>
    </users>
    
    <quotas>
        <default>
            <interval>
                <duration>3600</duration>
                <queries>0</queries>
                <errors>0</errors>
                <result_rows>0</result_rows>
                <read_rows>0</read_rows>
                <execution_time>0</execution_time>
            </interval>
        </default>
    </quotas>
</clickhouse>
EOF

    # Prometheus配置
    cat > "${SCRIPT_DIR}/config/prometheus.yml" << 'EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  # - "first_rules.yml"
  # - "second_rules.yml"

scrape_configs:
  - job_name: 'prometheus'
    static_configs:
      - targets: ['localhost:9090']
  
  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
  
  - job_name: 'mysql'
    static_configs:
      - targets: ['mysql-exporter:9104']
      
  - job_name: 'clickhouse'
    static_configs:
      - targets: ['clickhouse-warm:8123']
      
  - job_name: 'minio'
    static_configs:
      - targets: ['minio-cold:9000']
EOF

    log_success "配置文件创建完成"
}

deploy_services() {
    local profile=$1
    log_info "开始部署服务 (Profile: ${profile})..."
    
    cd "${SCRIPT_DIR}"
    
    # 拉取镜像
    log_info "拉取Docker镜像..."
    docker-compose --profile "${profile}" pull
    
    # 启动服务
    log_info "启动服务..."
    docker-compose --profile "${profile}" up -d
    
    # 等待服务启动
    log_info "等待服务启动..."
    sleep 10
    
    # 检查服务状态
    check_services_health
    
    log_success "服务部署完成"
}

check_services_health() {
    log_info "检查服务健康状态..."
    
    local all_healthy=true
    
    # 检查Redis
    if docker-compose exec -T redis-hot redis-cli ping | grep -q "PONG"; then
        log_success "Redis服务正常"
    else
        log_error "Redis服务异常"
        all_healthy=false
    fi
    
    # 检查MySQL
    if docker-compose exec -T mysql-cool mysqladmin ping -h localhost --silent; then
        log_success "MySQL服务正常"
    else
        log_error "MySQL服务异常"
        all_healthy=false
    fi
    
    # 检查ClickHouse
    if docker-compose exec -T clickhouse-warm clickhouse-client --query "SELECT 1" | grep -q "1"; then
        log_success "ClickHouse服务正常"
    else
        log_error "ClickHouse服务异常"
        all_healthy=false
    fi
    
    # 检查MinIO
    if curl -f http://localhost:9000/minio/health/live &> /dev/null; then
        log_success "MinIO服务正常"
    else
        log_error "MinIO服务异常"
        all_healthy=false
    fi
    
    if [ "$all_healthy" = true ]; then
        log_success "所有服务健康检查通过"
        show_service_info
    else
        log_error "部分服务健康检查失败，请检查日志"
        docker-compose logs --tail=50
    fi
}

show_service_info() {
    log_info "服务访问信息:"
    echo -e "${GREEN}======================================${NC}"
    echo -e "${BLUE}🔥 Redis (HOT):${NC}     localhost:6379"
    echo -e "${BLUE}🌡️  ClickHouse (WARM):${NC} localhost:8123 (HTTP), localhost:9000 (TCP)"
    echo -e "${BLUE}❄️  MySQL (COOL):${NC}    localhost:3306"
    echo -e "${BLUE}🧊 MinIO (COLD):${NC}     localhost:9001 (Console), localhost:9000 (API)"
    echo -e "${GREEN}======================================${NC}"
    echo -e "${YELLOW}默认密码请查看 ${ENV_FILE} 文件${NC}"
}

cleanup() {
    log_info "清理部署环境..."
    cd "${SCRIPT_DIR}"
    docker-compose down -v
    docker system prune -f
    log_success "清理完成"
}

backup() {
    log_info "执行数据备份..."
    cd "${SCRIPT_DIR}"
    docker-compose --profile backup up backup-service
    log_success "备份完成"
}

show_usage() {
    cat << EOF
用法: $0 [选项] <命令>

命令:
    deploy <environment> <profile>  部署四层存储架构
    status                         查看服务状态  
    stop                           停止所有服务
    restart                        重启所有服务
    cleanup                        清理部署环境
    backup                         执行数据备份
    logs <service>                 查看服务日志

参数:
    environment: development|testing|production (默认: development)
    profile: basic|production|monitoring|high-availability (默认: basic)

示例:
    $0 deploy development basic
    $0 deploy production monitoring  
    $0 status
    $0 logs redis-hot
EOF
}

# ===========================================
# 主程序
# ===========================================
main() {
    local command=${1:-"help"}
    
    case $command in
        deploy)
            local environment=${2:-$DEFAULT_ENVIRONMENT}
            local profile=${3:-$DEFAULT_PROFILE}
            check_prerequisites
            create_env_file "$environment"
            create_config_files
            deploy_services "$profile"
            ;;
        status)
            cd "${SCRIPT_DIR}"
            docker-compose ps
            ;;
        stop)
            log_info "停止所有服务..."
            cd "${SCRIPT_DIR}"
            docker-compose down
            log_success "所有服务已停止"
            ;;
        restart)
            log_info "重启所有服务..."
            cd "${SCRIPT_DIR}"
            docker-compose restart
            log_success "所有服务已重启"
            ;;
        cleanup)
            cleanup
            ;;
        backup)
            backup
            ;;
        logs)
            local service=${2:-""}
            cd "${SCRIPT_DIR}"
            if [ -n "$service" ]; then
                docker-compose logs -f "$service"
            else
                docker-compose logs -f
            fi
            ;;
        help|--help|-h)
            show_usage
            ;;
        *)
            log_error "未知命令: $command"
            show_usage
            exit 1
            ;;
    esac
}

# 执行主程序
main "$@"