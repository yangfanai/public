#!/usr/bin/env bash
set -euo pipefail

package_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$package_root"

required=(
  README.md SKILL.md IDENTITY.md SOUL.md AGENTS.md MEMORY-POLICY.md PRIVACY.md
  package.yaml INSTALL_PROMPT.md agents/openai.yaml LICENSE
  references/guided-self-inquiry.md references/memory-lifecycle.md
  references/conversation-modes.md schemas/memory-item.schema.json
  scripts/memory_manager.py scripts/privacy_scan.py
)

for path in "${required[@]}"; do
  test -s "$path"
done

python3 scripts/privacy_scan.py .

state_dir="$(mktemp -d)"
trap 'rm -rf "$state_dir"' EXIT
python3 scripts/memory_manager.py --root "$state_dir" init >/dev/null
python3 scripts/memory_manager.py --root "$state_dir" set-name --assistant-name "微光" >/dev/null
python3 scripts/memory_manager.py --root "$state_dir" remember \
  --type pattern \
  --status tentative \
  --confidence 0.4 \
  --content "任务定义不清时启动阻力可能升高，仍待验证。" >/dev/null
python3 scripts/memory_manager.py --root "$state_dir" list >/dev/null

printf 'reflective-companion smoke test passed\n'
