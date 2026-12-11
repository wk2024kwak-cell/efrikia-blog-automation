#!/usr/bin/env bash
# Claude가 Bash로 git commit을 실행하려 할 때만 검사한다. (jq 없이 stdin JSON 문자열만 확인)
input=$(cat)
printf '%s' "$input" | grep -q 'git commit' || exit 0

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
log="${TMPDIR:-/tmp}/hook-check.log"

# 프로젝트 가상환경의 python 우선 (Windows: .venv/Scripts, macOS/Linux: .venv/bin)
if [ -x .venv/Scripts/python.exe ]; then PY=.venv/Scripts/python.exe
elif [ -x .venv/bin/python ]; then PY=.venv/bin/python
else PY=python; fi

if ! "$PY" -m pytest -q >"$log" 2>&1; then
  echo "pytest 실패로 커밋을 차단했습니다. ($log)" >&2
  tail -n 25 "$log" >&2
  exit 2   # exit 2 = 도구 호출 차단, stderr가 Claude에게 전달됨
fi

# site/ 변경이 있고 hugo가 있으면 CI와 같은 경고 없는 빌드를 확인
if git status --porcelain -- site | grep -q . && command -v hugo >/dev/null 2>&1; then
  if ! hugo --minify --panicOnWarning -s site -d "${TMPDIR:-/tmp}/hook-hugo-public" >"$log" 2>&1; then
    echo "hugo --panicOnWarning 빌드 실패로 커밋을 차단했습니다. ($log)" >&2
    tail -n 25 "$log" >&2
    exit 2
  fi
fi
exit 0
