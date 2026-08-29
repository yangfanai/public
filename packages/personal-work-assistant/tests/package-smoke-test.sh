#!/usr/bin/env sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
required='README.md SKILL.md SOUL.md AGENTS.md package.yaml INSTALL_PROMPT.md agents/openai.yaml templates/preference-profile.md templates/task-card.md templates/work-plan.md templates/delivery-review.md templates/permission-confirmation.md references/permission-model.md references/preference-store.md references/research-standard.md examples/first-task.md adapters/codex.md adapters/openclaw.md adapters/workbuddy.md LICENSE'

for file in $required; do
  test -s "$root/$file" || { printf 'missing or empty: %s\n' "$file" >&2; exit 1; }
done

private_path='/'"Users/"
private_user='current '"user"
private_token='access '"token"
private_secret='app_'"secret"
private_account='个人'"账号"
if rg -n "$private_path|$private_user|$private_account|$private_token|$private_secret" "$root" --glob '!package-smoke-test.sh' >/dev/null 2>&1; then
  printf 'package contains a forbidden private reference\n' >&2
  exit 1
fi

printf 'personal-work-assistant package smoke test passed\n'
