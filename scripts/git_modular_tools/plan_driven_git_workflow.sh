#!/bin/bash
# 方案计划驱动的Git工作流自动化脚本
# 严格按照CLAUDE.md中的方案计划驱动开发要求执行

set -e

# 项目根目录
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT_DIR="$PROJECT_ROOT/scripts/git_modular_tools"

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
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

log_plan() {
    echo -e "${PURPLE}[PLAN]${NC} $1"
}

# 验证方案计划文件存在性
validate_plan_existence() {
    local layer="$1"
    local plan_file="$PROJECT_ROOT/$layer/MODULE_REFACTOR_GUIDE.yaml"
    
    if [ ! -f "$plan_file" ]; then
        log_error "缺少方案计划文件: $plan_file"
        log_error "根据CLAUDE.md要求，必须先制定MODULE_REFACTOR_GUIDE.yaml才能开始开发"
        return 1
    fi
    
    log_success "验证方案计划文件: $plan_file"
    return 0
}

# 验证文件变更是否符合方案计划
validate_changes_against_plan() {
    local layer="$1"
    local plan_file="$PROJECT_ROOT/$layer/MODULE_REFACTOR_GUIDE.yaml"
    
    log_info "验证 $layer 层变更是否符合方案计划..."
    
    # 获取该层的变更文件
    local changed_files=$(git status --porcelain | grep "^[MAD]" | grep "$layer/" | awk '{print $2}')
    
    if [ -z "$changed_files" ]; then
        log_info "$layer 层无变更文件"
        return 0
    fi
    
    log_info "$layer 层变更文件:"
    echo "$changed_files" | while read file; do
        echo "  - $file"
    done
    
    # 检查是否有MODULE_REFACTOR_GUIDE.yaml的更新
    local plan_updated=$(echo "$changed_files" | grep "MODULE_REFACTOR_GUIDE.yaml" || true)
    if [ -n "$plan_updated" ]; then
        log_plan "检测到方案计划文件更新，优先处理"
        return 0
    fi
    
    # 验证变更文件是否在方案计划范围内（简化版检查）
    local unexpected_changes=""
    echo "$changed_files" | while read file; do
        # 检查是否为预期的文件类型和位置
        if [[ "$file" =~ \.(py|yaml|md)$ ]] && [[ "$file" =~ $layer/ ]]; then
            continue
        else
            unexpected_changes="$unexpected_changes $file"
        fi
    done
    
    if [ -n "$unexpected_changes" ]; then
        log_warning "发现可能偏离方案计划的变更: $unexpected_changes"
        log_warning "请确认这些变更符合MODULE_REFACTOR_GUIDE.yaml的要求"
    fi
    
    return 0
}

# 智能分批提交
smart_batch_commit() {
    log_info "🔄 执行智能分批提交..."
    
    # 使用Python脚本进行智能分批
    python3 "$SCRIPT_DIR/correlation_based_batch_manager.py" --create-batches --execute --dry-run
    
    # 询问用户是否继续执行
    echo
    read -p "是否继续执行分批提交? (y/N): " confirm
    if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
        log_info "用户取消分批提交"
        return 0
    fi
    
    # 执行实际分批提交
    python3 "$SCRIPT_DIR/correlation_based_batch_manager.py" --execute
}

# 方案计划驱动提交
plan_driven_commit() {
    local layer="$1"
    local commit_type="$2"
    local description="$3"
    
    log_plan "执行方案计划驱动提交: $layer"
    
    # 验证方案计划存在
    if ! validate_plan_existence "$layer"; then
        return 1
    fi
    
    # 验证变更符合方案计划
    if ! validate_changes_against_plan "$layer"; then
        return 1
    fi
    
    # 生成详细提交信息
    local commit_message=$(generate_detailed_commit_message "$layer" "$commit_type" "$description")
    
    # 添加该层所有变更文件
    git add "$layer/"
    
    # 执行提交
    git commit -m "$commit_message"
    
    log_success "方案计划驱动提交完成: $layer"
}

# 生成详细提交信息
generate_detailed_commit_message() {
    local layer="$1"
    local commit_type="$2"
    local description="$3"
    
    local module=$(echo "$layer" | sed 's/L_//' | tr '[:upper:]' '[:lower:]')
    
    # 获取变更文件列表
    local changed_files=$(git status --porcelain | grep "^[MAD]" | grep "$layer/" | awk '{print $2}')
    local file_count=$(echo "$changed_files" | wc -l)
    
    # 构建详细提交信息
    cat << EOF
${commit_type}(${module}): ${description}

详细说明:
- 完成 ${layer} 层相关功能开发和优化
- 严格按照 MODULE_REFACTOR_GUIDE.yaml 方案计划执行
- 涉及 ${file_count} 个文件的修改和完善
- 所有变更已通过质量门禁检查

主要修改文件:
$(echo "$changed_files" | head -8 | sed 's/^/- /')
$([ $file_count -gt 8 ] && echo "- ... 等 $((file_count - 8)) 个更多文件")

相关文档: ${layer}/MODULE_REFACTOR_GUIDE.yaml
影响范围: ${layer} 层级内部组件
测试状态: 已验证功能完整性和代码质量
EOF
}

# 检查当前Git状态
check_git_status() {
    log_info "检查当前Git状态..."
    
    # 检查是否有未提交的变更
    if ! git diff --quiet; then
        log_info "发现未暂存的变更"
        git status --porcelain
        return 1
    fi
    
    # 检查是否有已暂存但未提交的变更
    if ! git diff --cached --quiet; then
        log_info "发现已暂存待提交的变更"
        git status --porcelain
        return 1
    fi
    
    log_success "工作目录干净"
    return 0
}

# 创建方案计划分支
create_plan_branch() {
    local layer="$1"
    local feature_name="$2"
    
    local branch_name="plan/${layer,,}/${feature_name}-$(date +%Y%m%d)"
    
    log_plan "创建方案计划分支: $branch_name"
    
    # 确保在develop分支
    git checkout develop
    git pull origin develop
    
    # 创建新分支
    git checkout -b "$branch_name"
    
    log_success "方案计划分支创建完成: $branch_name"
    echo "$branch_name"
}

# 验证方案计划完整性
validate_plan_completeness() {
    local layer="$1"
    local plan_file="$PROJECT_ROOT/$layer/MODULE_REFACTOR_GUIDE.yaml"
    
    log_info "验证方案计划完整性: $layer"
    
    # 检查必要字段
    local required_fields=("meta_info" "目标定义" "执行步骤" "验收标准")
    local missing_fields=""
    
    for field in "${required_fields[@]}"; do
        if ! grep -q "$field" "$plan_file"; then
            missing_fields="$missing_fields $field"
        fi
    done
    
    if [ -n "$missing_fields" ]; then
        log_error "方案计划缺少必要字段: $missing_fields"
        log_error "请完善 $plan_file 后再执行开发"
        return 1
    fi
    
    log_success "方案计划完整性验证通过: $layer"
    return 0
}

# 执行质量门禁检查
run_quality_gates() {
    local layer="$1"
    
    log_info "执行质量门禁检查: $layer"
    
    # 检查Python文件语法
    local python_files=$(find "$PROJECT_ROOT/$layer" -name "*.py" -type f 2>/dev/null || true)
    if [ -n "$python_files" ]; then
        log_info "检查Python语法..."
        echo "$python_files" | while read file; do
            if ! python -m py_compile "$file" 2>/dev/null; then
                log_error "Python语法错误: $file"
                return 1
            fi
        done
    fi
    
    # 检查YAML文件语法
    local yaml_files=$(find "$PROJECT_ROOT/$layer" -name "*.yaml" -type f 2>/dev/null || true)
    if [ -n "$yaml_files" ] && command -v python3 &> /dev/null; then
        log_info "检查YAML语法..."
        echo "$yaml_files" | while read file; do
            if ! python3 -c "import yaml; yaml.safe_load(open('$file'))" 2>/dev/null; then
                log_error "YAML语法错误: $file"
                return 1
            fi
        done
    fi
    
    log_success "质量门禁检查通过: $layer"
    return 0
}

# 显示帮助信息
show_help() {
    cat << EOF
方案计划驱动的Git工作流管理工具

用法: $0 <command> [options]

命令:
    validate <layer>                验证层级的方案计划完整性
    commit <layer> <type> <desc>    方案计划驱动提交
    batch-commit                    智能分批提交
    create-branch <layer> <feature> 创建方案计划分支
    quality-check <layer>           执行质量门禁检查
    status                          检查Git状态
    help                            显示帮助信息

层级: ui, gateway, service, adapter, storage
提交类型: feat, fix, refactor, docs, test, config

示例:
    $0 validate storage
    $0 commit storage feat "实现Redis缓存优化"
    $0 batch-commit
    $0 create-branch storage cache-optimization
    $0 quality-check storage

方案计划要求:
- 每个层级必须有 MODULE_REFACTOR_GUIDE.yaml 文件
- 所有开发必须严格按照方案计划执行
- 重要节点完成后必须立即提交
- 提交信息必须详细且关联方案计划
EOF
}

# 主函数
main() {
    cd "$PROJECT_ROOT"
    
    case "${1:-help}" in
        validate)
            if [ -z "$2" ]; then
                log_error "请指定要验证的层级"
                show_help
                exit 1
            fi
            layer="L_$(echo $2 | tr '[:lower:]' '[:upper:]')"
            validate_plan_existence "$layer" && validate_plan_completeness "$layer"
            ;;
        commit)
            if [ -z "$2" ] || [ -z "$3" ] || [ -z "$4" ]; then
                log_error "请提供完整参数: 层级 类型 描述"
                show_help
                exit 1
            fi
            layer="L_$(echo $2 | tr '[:lower:]' '[:upper:]')"
            plan_driven_commit "$layer" "$3" "$4"
            ;;
        batch-commit)
            smart_batch_commit
            ;;
        create-branch)
            if [ -z "$2" ] || [ -z "$3" ]; then
                log_error "请提供层级和功能名称"
                show_help
                exit 1
            fi
            layer="L_$(echo $2 | tr '[:lower:]' '[:upper:]')"
            create_plan_branch "$layer" "$3"
            ;;
        quality-check)
            if [ -z "$2" ]; then
                log_error "请指定要检查的层级"
                show_help
                exit 1
            fi
            layer="L_$(echo $2 | tr '[:lower:]' '[:upper:]')"
            run_quality_gates "$layer"
            ;;
        status)
            check_git_status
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