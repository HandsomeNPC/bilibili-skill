#!/usr/bin/env bash
# bilibili-skills 快速健康检查 — 验证核心模块和凭证是否可用
# 用法: bash ~/.hermes/skills/bilibili-skills/scripts/smoke-test.sh

set -e
SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo "=== bilibili-skills smoke test ==="

# 1. 登录凭证检查
echo -n "[login verify] ... "
RESULT=$(python3 "$SKILL_DIR/main.py" login verify '{}')
if echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d['success'] else 1)"; then
    UID=$(echo "$RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin)['uid'])")
    echo "✅ UID=$UID"
else
    echo "❌ 凭证无效或不存在"
    echo "$RESULT"
    exit 1
fi

# 2. 热门监控（无需凭证）
echo -n "[hot_monitor get_hot] ... "
RESULT=$(python3 "$SKILL_DIR/main.py" hot_monitor get_hot '{}')
if echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d['success'] else 1)"; then
    COUNT=$(echo "$RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('count','?'))")
    echo "✅ count=$COUNT"
else
    echo "❌"
    exit 1
fi

# 3. 热搜（无需凭证）
echo -n "[hot_monitor get_trending] ... "
RESULT=$(python3 "$SKILL_DIR/main.py" hot_monitor get_trending '{}')
if echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d['success'] else 1)"; then
    COUNT=$(echo "$RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('count','?'))")
    echo "✅ count=$COUNT"
else
    echo "❌"
    exit 1
fi

# 4. 创作中心数据（需要凭证）
echo -n "[data_ops overview] ... "
RESULT=$(python3 "$SKILL_DIR/main.py" data_ops overview '{}')
if echo "$RESULT" | python3 -c "import sys,json; d=json.load(sys.stdin); sys.exit(0 if d['success'] else 1)"; then
    echo "✅"
else
    echo "❌"
    exit 1
fi

echo "=== all tests passed ==="