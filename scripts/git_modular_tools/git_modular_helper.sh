#!/bin/bash
# Git分模块管理助手脚本
# 提供便捷的命令行接口和自动化工具

set -e

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT_DIR="$PROJECT_ROOT/scripts/git_modular_tools"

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

# 检查依赖
check_dependencies() {
    local deps=("git" "python3")
    
    for dep in "${deps[@]}"; do
        if ! command -v "$dep" &> /dev/null; then
            log_error "缺少依赖: $dep"
            exit 1
        fi
    done
    
    log_success "依赖检查通过"
}

# 初始化git模块化管理
init_modular_git() {
    log_info "初始化Git模块化管理..."
    
    # 创建必要的目录结构
    mkdir -p "$SCRIPT_DIR"/{reports,branch_info,configs}
    
    # 创建默认配置文件
    if [ ! -f "$SCRIPT_DIR/branch_config.json" ]; then
        cat > "$SCRIPT_DIR/branch_config.json" << EOF
{
    "main_branches": ["main", "develop"],
    "layer_prefixes": {
        "ui": "feature/ui",
        "gateway": "feature/gateway",
        "service": "feature/service", 
        "adapter": "feature/adapter",
        "storage": "feature/storage"
    },
    "commit_types": ["feat", "fix", "perf", "refactor", "docs", "test", "chore", "style"],
    "merge_strategies": {
        "single_layer": "squash",
        "cross_layer": "merge", 
        "hotfix": "cherry-pick"
    },
    "auto_cleanup": {
        "enabled": true,
        "keep_days": 30,
        "exclude_patterns": ["hotfix/*", "release/*"]
    }
}
EOF
        log_success "创建默认配置文件: branch_config.json"
    fi
    
    # 创建层级开发分支
    local layers=("ui" "gateway" "service" "adapter" "storage")
    for layer in "${layers[@]}"; do
        local branch_name="develop/$layer"
        if ! git show-ref --verify refs/heads/"$branch_name" &> /dev/null; then
            git checkout develop 2>/dev/null || git checkout -b develop
            git checkout -b "$branch_name"
            log_success "创建层级分支: $branch_name"
        else
            log_info "层级分支已存在: $branch_name"
        fi
    done
    
    git checkout develop 2>/dev/null || git checkout main
    log_success "Git模块化管理初始化完成"
}

# 快速创建功能分支
create_feature() {
    local layer="$1"
    local module="$2" 
    local feature="$3"
    local base_branch="${4:-develop}"
    
    if [ -z "$layer" ] || [ -z "$module" ] || [ -z "$feature" ]; then
        log_error "用法: create_feature <layer> <module> <feature> [base_branch]"
        echo "示例: create_feature storage hot cache-optimization"
        exit 1
    fi
    
    log_info "创建功能分支: $layer/$module-$feature"
    python3 "$SCRIPT_DIR/git_branch_manager.py" create "$layer" "$module" "$feature" --base "$base_branch"
}

# 智能提交
smart_commit() {
    local layer="$1"
    local module="$2"
    local type="$3"
    local description="$4"
    
    if [ -z "$layer" ] || [ -z "$module" ] || [ -z "$type" ] || [ -z "$description" ]; then
        log_error "用法: smart_commit <layer> <module> <type> <description>"
        echo "类型: feat, fix, perf, refactor, docs, test, chore, style"
        echo "示例: smart_commit storage hot feat '添加Redis集群支持'"
        exit 1
    fi
    
    # 检查是否有未暂存的更改
    if ! git diff --quiet; then
        log_info "发现未暂存的更改，准备提交..."
        python3 "$SCRIPT_DIR/git_branch_manager.py" commit "$layer" "$module" "$type" "$description"
    else
        log_warning "没有发现更改"
    fi
}

# 合并分析
analyze_merge() {
    local source="$1"
    local target="$2"
    
    if [ -z "$source" ] || [ -z "$target" ]; then
        log_error "用法: analyze_merge <source_branch> <target_branch>"
        exit 1
    fi
    
    log_info "分析合并影响: $source -> $target"
    python3 "$SCRIPT_DIR/git_branch_manager.py" analyze "$source" "$target" | jq '.' 2>/dev/null || python3 "$SCRIPT_DIR/git_branch_manager.py" analyze "$source" "$target"
}

# 生成项目状态报告
generate_status_report() {
    log_info "生成项目状态报告..."
    
    # 分支状态报告
    python3 "$SCRIPT_DIR/git_branch_manager.py" status > "$SCRIPT_DIR/reports/branch_status.md"
    log_success "分支状态报告: reports/branch_status.md"
    
    # 模块依赖分析
    if [ -f "$SCRIPT_DIR/module_dependency_map.py" ]; then
        python3 "$SCRIPT_DIR/module_dependency_map.py"
        log_success "模块依赖分析: reports/module_dependencies.md"
    fi
    
    # Git统计信息
    cat > "$SCRIPT_DIR/reports/git_stats.md" << EOF
# Git统计信息
生成时间: $(date)

## 提交统计
\`\`\`
$(git log --oneline --since="1 month ago" | wc -l) 个提交 (近一个月)
$(git log --oneline --since="1 week ago" | wc -l) 个提交 (近一周)
\`\`\`

## 贡献者统计
\`\`\`
$(git shortlog -sn --since="1 month ago")
\`\`\`

## 最近提交
\`\`\`
$(git log --oneline -10)
\`\`\`
EOF
    
    log_success "综合状态报告生成完成"
    ls -la "$SCRIPT_DIR/reports/"
}

# 自动清理
auto_cleanup() {
    local dry_run="${1:-true}"
    
    log_info "执行自动清理..."
    
    if [ "$dry_run" = "true" ]; then
        python3 "$SCRIPT_DIR/git_branch_manager.py" cleanup
        log_info "这是预览模式，使用 'auto_cleanup false' 执行实际清理"
    else
        python3 "$SCRIPT_DIR/git_branch_manager.py" cleanup --execute
        log_success "自动清理完成"
    fi
}

# 同步所有层级分支
sync_layers() {
    log_info "同步所有层级分支到develop..."
    
    local layers=("ui" "gateway" "service" "adapter" "storage")
    local failed_layers=()
    
    for layer in "${layers[@]}"; do
        local layer_branch="develop/$layer"
        
        if git show-ref --verify refs/heads/"$layer_branch" &> /dev/null; then
            log_info "同步 $layer_branch -> develop"
            
            if ! git checkout develop || ! git merge "$layer_branch"; then
                failed_layers+=("$layer")
                log_error "同步失败: $layer_branch"
                git merge --abort 2>/dev/null || true
            else
                log_success "同步成功: $layer_branch"
            fi
        else
            log_warning "层级分支不存在: $layer_branch"
        fi
    done
    
    if [ ${#failed_layers[@]} -gt 0 ]; then
        log_error "以下层级同步失败: ${failed_layers[*]}"
        exit 1
    else
        log_success "所有层级同步完成"
    fi
}

# 快速检查项目健康状态
health_check() {
    log_info "执行项目健康检查..."
    
    # 检查是否有未提交的更改
    if ! git diff --quiet; then
        log_warning "存在未提交的更改"
        git status --porcelain
    else
        log_success "工作目录干净"
    fi
    
    # 检查是否有未推送的提交
    local current_branch=$(git branch --show-current)
    local unpushed=$(git log origin/"$current_branch".."$current_branch" --oneline 2>/dev/null | wc -l || echo "0")
    
    if [ "$unpushed" -gt 0 ]; then
        log_warning "存在 $unpushed 个未推送的提交"
    else
        log_success "所有提交已同步"
    fi
    
    # 检查分支状态
    local total_branches=$(git branch | wc -l)
    local feature_branches=$(git branch | grep -c "feature/" || echo "0")
    
    log_info "分支统计: 总共 $total_branches 个分支，其中 $feature_branches 个功能分支"
    
    # 检查配置文件
    if [ -f "$SCRIPT_DIR/branch_config.json" ]; then
        log_success "配置文件存在"
    else
        log_warning "配置文件缺失，建议运行 'init' 命令"
    fi
    
    log_success "健康检查完成"
}

# 交互式工作流
interactive_workflow() {
    echo "🚀 Git模块化管理交互式工作流"
    echo
    
    PS3="请选择操作: "
    options=(
        "创建功能分支"
        "智能提交"
        "合并分析" 
        "生成状态报告"
        "同步层级分支"
        "自动清理"
        "健康检查"
        "退出"
    )
    
    select opt in "${options[@]}"; do
        case $opt in
            "创建功能分支")
                read -p "请输入层级 (ui/gateway/service/adapter/storage): " layer
                read -p "请输入模块名: " module  
                read -p "请输入功能名: " feature
                create_feature "$layer" "$module" "$feature"
                ;;
            "智能提交")
                read -p "请输入层级: " layer
                read -p "请输入模块: " module
                read -p "请输入类型 (feat/fix/perf/refactor/docs/test/chore/style): " type
                read -p "请输入描述: " description
                smart_commit "$layer" "$module" "$type" "$description"
                ;;
            "合并分析")
                read -p "请输入源分支: " source
                read -p "请输入目标分支: " target
                analyze_merge "$source" "$target"
                ;;
            "生成状态报告")
                generate_status_report
                ;;
            "同步层级分支")
                sync_layers
                ;;
            "自动清理")
                auto_cleanup false
                ;;
            "健康检查")
                health_check
                ;;
            "退出")
                break
                ;;
            *) 
                echo "无效选项 $REPLY"
                ;;
        esac
        echo
    done
}

# 显示使用帮助
show_help() {
    cat << EOF
Git模块化管理助手 - lianghuakaifa_v2

用法: $0 <command> [options]

命令:
    init                    初始化Git模块化管理
    create <layer> <module> <feature> [base]  创建功能分支
    commit <layer> <module> <type> <desc>     智能提交
    analyze <source> <target>                 分析合并影响
    status                  生成状态报告
    sync                    同步层级分支
    cleanup [execute]       自动清理已合并分支
    health                  健康检查
    interactive            交互式工作流
    help                    显示帮助

示例:
    $0 init
    $0 create storage hot cache-optimization
    $0 commit storage hot feat "添加Redis集群支持"
    $0 analyze feature/storage/hot-cache develop
    $0 status
    $0 cleanup execute

层级: ui, gateway, service, adapter, storage
提交类型: feat, fix, perf, refactor, docs, test, chore, style
EOF
}

# 主函数
main() {
    cd "$PROJECT_ROOT"
    
    case "${1:-help}" in
        init)
            check_dependencies
            init_modular_git
            ;;
        create)
            create_feature "$2" "$3" "$4" "$5"
            ;;
        commit)
            smart_commit "$2" "$3" "$4" "$5"
            ;;
        analyze)
            analyze_merge "$2" "$3"
            ;;
        status)
            generate_status_report
            ;;
        sync)
            sync_layers
            ;;
        cleanup)
            auto_cleanup "${2:-true}"
            ;;
        health)
            health_check
            ;;
        interactive)
            interactive_workflow
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            log_error "未知命令: $1"
            show_help
            exit 1
            ;;
    esac
}

# 执行主函数
main "$@"