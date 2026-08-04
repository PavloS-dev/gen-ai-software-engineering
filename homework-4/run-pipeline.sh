#!/usr/bin/env bash
#
# Single-command runner for the 4-agent (+2 helper) bug-fix pipeline.
#
# Usage:
#   ./run-pipeline.sh [bug-id]     # defaults to 001
#
# Runs, in order, against context/bugs/<bug-id>/:
#   Bug Researcher -> Bug Research Verifier -> Bug Planner
#   -> Bug Fixer -> Security Verifier -> Unit Test Generator
#
# Each stage is a non-interactive `claude -p` call. The stage's *.agent.md
# file is passed as an appended system prompt (its role/model/process), the
# model is set per TASKS.md's per-agent model choice, and --allowedTools
# scopes what each stage is technically permitted to do (e.g. the Security
# Verifier has no Edit access at all -- report-only is enforced, not just
# requested). Because every stage runs with this directory as its cwd, the
# skills under .claude/skills/ auto-load for every call -- no manual
# per-agent invocation and no manual skill loading is required.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

BUG_ID="${1:-001}"
BASE="context/bugs/${BUG_ID}"
LOG_DIR="logs"
CLAUDE_BIN="${CLAUDE_BIN:-claude}"

mkdir -p "$LOG_DIR" "${BASE}/research"

if [[ ! -f "${BASE}/bug-context.md" ]]; then
  echo "ERROR: ${BASE}/bug-context.md not found. Nothing to run the pipeline against." >&2
  exit 1
fi

run_stage() {
  local name="$1" agent_file="$2" model="$3" tools="$4" user_prompt="$5"
  echo "=== Stage: ${name} (model: ${model}) ==="
  local system_prompt
  system_prompt="$(cat "agents/${agent_file}")"
  if ! "$CLAUDE_BIN" -p "$user_prompt" \
      --append-system-prompt "$system_prompt" \
      --model "$model" \
      --permission-mode acceptEdits \
      --allowedTools "$tools" \
      --output-format text \
      --no-session-persistence \
      > "${LOG_DIR}/${name}.log" 2> "${LOG_DIR}/${name}.err"; then
    echo "ERROR: stage '${name}' failed to run. See ${LOG_DIR}/${name}.err" >&2
    exit 1
  fi
  cat "${LOG_DIR}/${name}.log"
  echo
}

gate_file_exists() {
  local path="$1" stage="$2"
  if [[ ! -f "$path" ]]; then
    echo "ERROR: expected output '${path}' from stage '${stage}' was not created. Stopping pipeline." >&2
    exit 1
  fi
}

gate_research_verified() {
  local path="${BASE}/research/verified-research.md"
  gate_file_exists "$path" "research-verifier"
  if grep -qE '\*\*Result\*\*:[[:space:]]*FAIL' "$path"; then
    echo "ERROR: research verification FAILED (research-quality-measurement gate). See ${path}. Stopping pipeline before planning on unverified research." >&2
    exit 1
  fi
}

gate_fix_completed() {
  local path="${BASE}/fix-summary.md"
  gate_file_exists "$path" "bug-fixer"
  if grep -A2 '## Overall Status' "$path" | grep -qi 'STOPPED'; then
    echo "ERROR: bug fixer stopped before completing all planned changes. See ${path}. Stopping pipeline before security/test stages review an incomplete fix." >&2
    exit 1
  fi
}

echo "Running pipeline for bug context: ${BASE}"
echo

# 1. Bug Researcher
run_stage "01-bug-researcher" "bug-researcher.agent.md" "sonnet" \
  "Read,Grep,Glob,Write" \
  "Bug context folder: ${BASE}. Read ${BASE}/bug-context.md, investigate the codebase, and write ${BASE}/research/codebase-research.md exactly as specified in your role."
gate_file_exists "${BASE}/research/codebase-research.md" "bug-researcher"

# 2. Bug Research Verifier
run_stage "02-research-verifier" "research-verifier.agent.md" "opus" \
  "Read,Grep,Glob,Write" \
  "Bug context folder: ${BASE}. Verify ${BASE}/research/codebase-research.md against the real source and write ${BASE}/research/verified-research.md exactly as specified in your role, using the research-quality-measurement skill."
gate_research_verified

# 3. Bug Planner
run_stage "03-bug-planner" "bug-planner.agent.md" "sonnet" \
  "Read,Grep,Glob,Write" \
  "Bug context folder: ${BASE}. Read ${BASE}/research/verified-research.md and write ${BASE}/implementation-plan.md exactly as specified in your role."
gate_file_exists "${BASE}/implementation-plan.md" "bug-planner"

# 4. Bug Fixer
run_stage "04-bug-fixer" "bug-fixer.agent.md" "sonnet" \
  "Read,Grep,Glob,Edit,Write,Bash(.venv/bin/python*)" \
  "Bug context folder: ${BASE}. Read ${BASE}/implementation-plan.md, apply the changes to the real source, run the plan's test command after each change, and write ${BASE}/fix-summary.md exactly as specified in your role."
gate_fix_completed

# 5. Security Verifier
run_stage "05-security-verifier" "security-verifier.agent.md" "opus" \
  "Read,Grep,Glob,Write" \
  "Bug context folder: ${BASE}. Read ${BASE}/fix-summary.md and the changed files, and write ${BASE}/security-report.md exactly as specified in your role. You have no Edit access in this stage -- report only."
gate_file_exists "${BASE}/security-report.md" "security-verifier"

# 6. Unit Test Generator
run_stage "06-unit-test-generator" "unit-test-generator.agent.md" "haiku" \
  "Read,Grep,Glob,Write,Bash(.venv/bin/python*)" \
  "Bug context folder: ${BASE}. Read ${BASE}/fix-summary.md and the changed files, generate FIRST-compliant tests for the changed code using the unit-tests-FIRST skill, run the full test suite, and write ${BASE}/test-report.md exactly as specified in your role."
gate_file_exists "${BASE}/test-report.md" "unit-test-generator"

echo "=== Pipeline complete for bug ${BUG_ID} ==="
echo "Reports:"
echo "  ${BASE}/research/codebase-research.md"
echo "  ${BASE}/research/verified-research.md"
echo "  ${BASE}/implementation-plan.md"
echo "  ${BASE}/fix-summary.md"
echo "  ${BASE}/security-report.md"
echo "  ${BASE}/test-report.md"
