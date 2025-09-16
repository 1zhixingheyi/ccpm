#!/bin/bash

# Safe Epic Start Script with Memory Management
# Prevents Node.js memory overflow during parallel execution

set -e

EPIC_NAME="$1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MEMORY_SCRIPT="$SCRIPT_DIR/memory-optimization.js"

if [ -z "$EPIC_NAME" ]; then
    echo "Usage: $0 <epic-name>"
    echo "Example: $0 requirements"
    exit 1
fi

echo "🚀 Starting Epic: $EPIC_NAME with Memory Management"
echo "=================================================="

# Check if epic exists
EPIC_DIR=".claude/epics/$EPIC_NAME"
if [ ! -d "$EPIC_DIR" ]; then
    echo "❌ Epic directory not found: $EPIC_DIR"
    exit 1
fi

# Show current memory status
echo "📊 Pre-execution Memory Status:"
node "$MEMORY_SCRIPT" status
echo ""

# Create temp directory for logs
mkdir -p .claude/temp

# Start memory-managed execution
echo "🔧 Starting memory-managed parallel execution..."
node "$MEMORY_SCRIPT" epic "$EPIC_NAME" &
MANAGER_PID=$!

echo "✅ Memory manager started with PID: $MANAGER_PID"
echo "📋 Tasks will be executed based on available system resources"
echo ""
echo "💡 Monitor progress with:"
echo "  - Watch logs: tail -f .claude/temp/task-*-result.log"
echo "  - Check status: node $MEMORY_SCRIPT status"
echo "  - Stop manager: kill $MANAGER_PID"
echo ""

# Wait for user input to stop
echo "Press Enter to stop the memory manager..."
read -r

echo "🛑 Stopping memory manager..."
kill $MANAGER_PID 2>/dev/null || true

echo "✅ Epic start completed."