#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
AGY_CONFIG="${HOME}/.gemini/config"
SKILL_DEST="${AGY_CONFIG}/skills/god-mode"
SCRIPT_DEST="${AGY_CONFIG}/scripts/god_mode_guard.py"
BACKUP_DIR="${AGY_CONFIG}/backups/god-mode-install-$(date +%Y%m%d-%H%M%S)"

mkdir -p "${AGY_CONFIG}/skills" "${AGY_CONFIG}/scripts"

if [ -d "${SKILL_DEST}" ]; then
  mkdir -p "${BACKUP_DIR}"
  cp -R "${SKILL_DEST}" "${BACKUP_DIR}/god-mode-skill"
  echo "Backed up existing skill to ${BACKUP_DIR}/god-mode-skill"
fi

if [ -f "${SCRIPT_DEST}" ]; then
  mkdir -p "${BACKUP_DIR}"
  cp "${SCRIPT_DEST}" "${BACKUP_DIR}/god_mode_guard.py"
  echo "Backed up existing hook script to ${BACKUP_DIR}/god_mode_guard.py"
fi

rm -rf "${SKILL_DEST}"
cp -R "${REPO_ROOT}/skills/god-mode" "${SKILL_DEST}"
cp "${REPO_ROOT}/hooks/antigravity/god_mode_guard.py" "${SCRIPT_DEST}"
chmod +x "${SCRIPT_DEST}"

echo ""
echo "Installed:"
echo "  - Skill: ${SKILL_DEST}/SKILL.md"
echo "  - Hook:  ${SCRIPT_DEST}"
echo ""
echo "Next manual steps (kept non-destructive so your existing config is never overwritten):"
echo "  1. Merge rules/AGENTS.snippet.md into ${AGY_CONFIG}/AGENTS.md"
echo "  2. Merge rules/COMMUNICATION.snippet.md into ${AGY_CONFIG}/USER.md"
echo "  3. Merge hooks/antigravity/hooks.json into ${AGY_CONFIG}/hooks.json"
