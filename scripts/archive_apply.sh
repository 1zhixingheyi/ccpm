#!/usr/bin/env bash
set -euo pipefail

# Usage: bash scripts/archive_apply.sh [coverage_artifacts] [test_outputs] [root_temp_and_reports]

TS=$(date +%Y%m%d_%H%M%S)
BASE="backup/${TS}"
COV_DIR="${BASE}/coverage"
TEST_OUT_DIR="${BASE}/tests_outputs"
ROOT_REP_DIR="${BASE}/root_reports"
mkdir -p "$COV_DIR" "$TEST_OUT_DIR" "$ROOT_REP_DIR"

MOVED_LIST="${BASE}/MOVED.list"
: > "$MOVED_LIST"

move_item() {
  local src="$1"; local dest="$2"
  if [ -e "$src" ]; then
    mkdir -p "$(dirname "$dest")"
    mv "$src" "$dest"
    printf '%s -> %s\n' "$src" "$dest" >> "$MOVED_LIST"
  fi
}

apply_coverage() {
  for item in .coverage htmlcov .pytest_cache; do
    [ -e "$item" ] || continue
    move_item "$item" "$COV_DIR/$(basename "$item")"
  done
}

apply_test_outputs() {
  for d in tests/logs tests/outputs tests/results tests/reports; do
    [ -d "$d" ] || continue
    move_item "$d" "$TEST_OUT_DIR/$(basename "$d")"
    mkdir -p "$d"  # recreate empty dir
  done
}

apply_root_reports() {
  local patterns=(
    'four_layer_storage_test_*.json'
    'l_storage_verification.log'
    'l_storage_verification_report.json'
    'storage_fix_*.log'
    'storage_health_report_*.json'
    '数据库连接诊断报告_*.json'
    'tmp_converter_full.txt'
    'tmp_print_cfg.py'
    'temp_view.txt'
    'nul'
    'null'
    'dump.rdb'
  )
  for pat in "${patterns[@]}"; do
    for f in $pat; do
      [ -e "$f" ] || continue
      move_item "$f" "$ROOT_REP_DIR/$(basename "$f")"
    done
  done
}

for cat in "$@"; do
  case "$cat" in
    coverage_artifacts) apply_coverage;;
    test_outputs) apply_test_outputs;;
    root_temp_and_reports) apply_root_reports;;
    *) echo "skip unknown category: $cat";;
  esac
done

APPLY_MD="${BASE}/MANIFEST_${TS}_apply.md"
{
  echo "# 迁移清单（已执行）"
  echo "时间戳: ${TS}"
  echo
  echo "## 源路径 -> 目标路径"
  if [ -s "$MOVED_LIST" ]; then
    cat "$MOVED_LIST"
  else
    echo "(无匹配项被迁移)"
  fi
} > "$APPLY_MD"

ROLLBACK_SH="backup/ROLLBACK_${TS}.sh"
{
  echo "#!/usr/bin/env bash"
  echo "set -euo pipefail"
  echo "LIST=\"${MOVED_LIST}\""
  echo "while IFS=' -> ' read -r FROM TO; do"
  echo "  [ -n \"\$FROM\" ] || continue"
  echo "  if [ -e \"\$TO\" ]; then"
  echo "    mkdir -p \"\$(dirname \"\$FROM\")\""
  echo "    mv \"\$TO\" \"\$FROM\""
  echo "    echo \"rollback: \$TO -> \$FROM\""
  echo "  fi"
  echo "done < \"\$LIST\""
} > "$ROLLBACK_SH"
chmod +x "$ROLLBACK_SH"

echo "✅ 已迁移分类: $*"
echo "📄 清单: $APPLY_MD"
echo "↩️ 回滚脚本: $ROLLBACK_SH"
