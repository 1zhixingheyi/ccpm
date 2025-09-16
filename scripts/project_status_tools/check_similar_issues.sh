#!/bin/bash
# -*- coding: utf-8 -*-

# 同类问题检查脚本
# Author: 多专家决策系统
# Created: 2025-09-04
# Version: 1.0.0
#
# Description:
#     检查项目中的同类问题，确保修复一个问题时
#     其他类似问题也被发现和处理。

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 日志函数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# 检查配置一致性
check_config_consistency() {
    log_info "=== 检查配置一致性 ==="
    
    local issues_found=0
    
    # 检查数据库配置
    log_info "检查数据库连接配置..."
    local db_configs=$(grep -r "localhost:3306\|localhost:6379\|localhost:9000\|localhost:9001" . \
        --exclude-dir=node_modules \
        --exclude-dir=.git \
        --exclude-dir=__pycache__ \
        --exclude-dir=.pytest_cache \
        --include="*.py" \
        --include="*.yaml" \
        --include="*.yml" \
        --include="*.json" \
        --include="*.md" 2>/dev/null || true)
    
    if [ -n "$db_configs" ]; then
        echo "$db_configs" | while IFS= read -r line; do
            echo "  $line"
        done
        log_success "找到 $(echo "$db_configs" | wc -l) 个数据库配置引用"
    else
        log_warning "未找到数据库配置引用"
    fi
    
    # 检查端口配置
    log_info "检查端口配置一致性..."
    local port_configs=$(grep -r ":8000\|:3306\|:6379\|:9000\|:9001" . \
        --exclude-dir=node_modules \
        --exclude-dir=.git \
        --exclude-dir=__pycache__ \
        --include="*.py" \
        --include="*.yaml" \
        --include="*.yml" \
        --include="*.json" 2>/dev/null || true)
    
    if [ -n "$port_configs" ]; then
        echo "$port_configs" | head -10
        local port_count=$(echo "$port_configs" | wc -l)
        if [ $port_count -gt 10 ]; then
            log_info "... 还有 $((port_count - 10)) 个端口配置"
        fi
    fi
    
    # 检查密码配置 (注意安全)
    log_info "检查认证配置模式..."
    local auth_configs=$(grep -r "860721\|lianghua_minio\|liuyan860721\|password\|token" . \
        --exclude-dir=node_modules \
        --exclude-dir=.git \
        --exclude-dir=__pycache__ \
        --include="*.py" \
        --include="*.yaml" \
        --include="*.yml" \
        --exclude="*.md" 2>/dev/null | head -5 || true)
    
    if [ -n "$auth_configs" ]; then
        echo "$auth_configs"
        log_warning "发现认证配置，请确保生产环境使用环境变量"
    fi
    
    return $issues_found
}

# 检查状态描述一致性
check_status_descriptions() {
    log_info "=== 检查状态描述一致性 ==="
    
    # 查找所有状态描述
    local status_patterns=(
        "完整实现"
        "开发中"
        "未开始"
        "生产就绪"
        "基础框架"
        "待开发"
        "已完成"
    )
    
    for pattern in "${status_patterns[@]}"; do
        log_info "检查状态模式: $pattern"
        local matches=$(grep -r "$pattern" . \
            --exclude-dir=node_modules \
            --exclude-dir=.git \
            --exclude-dir=__pycache__ \
            --include="*.md" \
            --include="*.yaml" \
            --include="*.yml" 2>/dev/null || true)
        
        if [ -n "$matches" ]; then
            local count=$(echo "$matches" | wc -l)
            log_success "找到 $count 个 '$pattern' 状态引用"
            
            # 显示前3个匹配
            echo "$matches" | head -3 | while IFS= read -r line; do
                echo "  $line"
            done
            
            if [ $count -gt 3 ]; then
                log_info "  ... 还有 $((count - 3)) 个匹配"
            fi
        fi
        echo
    done
}

# 检查导入语句一致性
check_import_consistency() {
    log_info "=== 检查导入语句一致性 ==="
    
    # 检查相对导入 vs 绝对导入
    log_info "检查导入模式..."
    
    local relative_imports=$(find . -name "*.py" \
        -not -path "./node_modules/*" \
        -not -path "./.git/*" \
        -not -path "./__pycache__/*" \
        -exec grep -l "from \.\." {} \; 2>/dev/null || true)
    
    if [ -n "$relative_imports" ]; then
        log_warning "发现相对导入文件:"
        echo "$relative_imports" | head -5
        log_info "建议检查是否应该使用绝对导入"
    else
        log_success "未发现相对导入问题"
    fi
    
    # 检查常见导入错误
    local import_issues=$(grep -r "from.*import.*\*" . \
        --include="*.py" \
        --exclude-dir=node_modules \
        --exclude-dir=.git \
        --exclude-dir=__pycache__ 2>/dev/null | head -5 || true)
    
    if [ -n "$import_issues" ]; then
        log_warning "发现通配符导入 (可能有问题):"
        echo "$import_issues"
    fi
}

# 检查配置文件模式
check_config_patterns() {
    log_info "=== 检查配置文件模式 ==="
    
    # 查找配置文件
    local config_files=$(find . \
        \( -name "config.py" -o -name "settings.py" -o -name "configuration.py" \
        -o -name "config.yaml" -o -name "config.yml" -o -name "settings.yaml" \
        -o -name ".env*" -o -name "*.env" \) \
        -not -path "./node_modules/*" \
        -not -path "./.git/*" 2>/dev/null || true)
    
    if [ -n "$config_files" ]; then
        log_success "找到配置文件:"
        echo "$config_files" | while IFS= read -r file; do
            echo "  $file"
            
            # 检查是否有硬编码敏感信息
            local sensitive=$(grep -i "password\|secret\|key\|token" "$file" 2>/dev/null | head -2 || true)
            if [ -n "$sensitive" ]; then
                log_warning "    发现可能的敏感信息:"
                echo "$sensitive" | sed 's/^/      /'
            fi
        done
    else
        log_info "未找到配置文件"
    fi
}

# 检查API接口一致性
check_api_consistency() {
    log_info "=== 检查API接口一致性 ==="
    
    # 查找API端点定义
    local api_patterns=(
        "@app\.route"
        "@router\."
        "app\.get\|app\.post\|app\.put\|app\.delete"
        "APIRouter"
        "FastAPI"
    )
    
    for pattern in "${api_patterns[@]}"; do
        local matches=$(grep -r "$pattern" . \
            --include="*.py" \
            --exclude-dir=node_modules \
            --exclude-dir=.git \
            --exclude-dir=__pycache__ 2>/dev/null | wc -l || true)
        
        if [ $matches -gt 0 ]; then
            log_success "找到 $matches 个 $pattern 模式"
        fi
    done
    
    # 检查路由前缀一致性
    local route_prefixes=$(grep -r "prefix=" . \
        --include="*.py" \
        --exclude-dir=node_modules \
        --exclude-dir=.git 2>/dev/null || true)
    
    if [ -n "$route_prefixes" ]; then
        log_info "路由前缀:"
        echo "$route_prefixes" | head -5
    fi
}

# 检查测试文件覆盖
check_test_coverage() {
    log_info "=== 检查测试文件覆盖 ==="
    
    # 查找测试文件
    local test_files=$(find . -name "test_*.py" -o -name "*_test.py" \
        -not -path "./node_modules/*" \
        -not -path "./.git/*" 2>/dev/null || true)
    
    # 查找源文件
    local source_files=$(find . -name "*.py" \
        -not -path "./node_modules/*" \
        -not -path "./.git/*" \
        -not -path "./__pycache__/*" \
        -not -path "./tests/*" \
        -not -name "test_*.py" \
        -not -name "*_test.py" 2>/dev/null || true)
    
    local test_count=$(echo "$test_files" | wc -l)
    local source_count=$(echo "$source_files" | wc -l)
    
    if [ -n "$test_files" ] && [ $test_count -gt 0 ]; then
        log_success "找到 $test_count 个测试文件"
    else
        test_count=0
        log_warning "未找到测试文件"
    fi
    
    if [ -n "$source_files" ] && [ $source_count -gt 0 ]; then
        log_info "找到 $source_count 个源文件"
        
        if [ $test_count -gt 0 ]; then
            local coverage_ratio=$(echo "scale=2; $test_count * 100 / $source_count" | bc 2>/dev/null || echo "0")
            log_info "测试覆盖率估算: ${coverage_ratio}%"
        fi
    fi
}

# 生成问题汇总
generate_summary() {
    log_info "=== 检查汇总 ==="
    
    local total_files=$(find . -type f \
        -not -path "./node_modules/*" \
        -not -path "./.git/*" \
        -not -path "./__pycache__/*" 2>/dev/null | wc -l)
    
    local py_files=$(find . -name "*.py" \
        -not -path "./node_modules/*" \
        -not -path "./.git/*" \
        -not -path "./__pycache__/*" 2>/dev/null | wc -l)
    
    local ts_files=$(find . -name "*.ts" -o -name "*.tsx" \
        -not -path "./node_modules/*" 2>/dev/null | wc -l)
    
    log_success "项目文件统计:"
    echo "  总文件数: $total_files"
    echo "  Python文件: $py_files"
    echo "  TypeScript文件: $ts_files"
    
    log_info "建议后续操作:"
    echo "  1. 运行 'python scripts/check_project_status.py' 获取详细状态"
    echo "  2. 运行 'python scripts/check_doc_sync.py' 检查文档同步"
    echo "  3. 对发现的问题进行修复"
    echo "  4. 重要变更启动多专家审核"
}

# 主函数
main() {
    local start_time=$(date +%s)
    
    log_info "开始同类问题检查 - $(date '+%Y-%m-%d %H:%M:%S')"
    log_info "项目路径: $(pwd)"
    echo
    
    # 检查必要工具
    if ! command -v bc &> /dev/null; then
        log_warning "bc 工具未安装，某些计算功能将不可用"
    fi
    
    # 执行各项检查
    check_config_consistency
    echo
    check_status_descriptions
    echo
    check_import_consistency
    echo
    check_config_patterns
    echo
    check_api_consistency
    echo
    check_test_coverage
    echo
    generate_summary
    
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    
    echo
    log_success "同类问题检查完成! 用时: ${duration}秒"
    
    # 如果有参数，生成报告文件
    if [ $# -gt 0 ] && [ "$1" = "--output" ] && [ -n "$2" ]; then
        log_info "保存报告到: $2"
        main > "$2" 2>&1
    fi
}

# 参数处理
if [ $# -eq 1 ] && [ "$1" = "--help" ]; then
    echo "同类问题检查脚本"
    echo
    echo "用法:"
    echo "  $0                    # 运行检查"
    echo "  $0 --output FILE     # 保存结果到文件"
    echo "  $0 --help            # 显示帮助"
    echo
    echo "功能:"
    echo "  - 检查配置一致性"
    echo "  - 检查状态描述一致性" 
    echo "  - 检查导入语句模式"
    echo "  - 检查API接口一致性"
    echo "  - 检查测试覆盖情况"
    exit 0
fi

# 执行主函数
main "$@"