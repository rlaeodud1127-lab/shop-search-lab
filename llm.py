"""LLM에게 글을 보내고 답을 받는다. API 키 없이 지급받은 Claude 구독으로 돌아간다.

- 기본: Claude Code의 `claude -p` 명령을 부른다. (먼저 `claude`를 한 번 실행해 로그인해 둘 것)
- LLM_CLI=codex 로 두면 `codex exec`를 부른다.
- FAKE_LLM=1 로 두면 LLM을 부르지 않고 규칙대로 가짜 답을 만든다. 돈과 시간이 들지 않아 흐름 확인용으로 쓴다.
"""

import os
import re
import shutil
import subprocess


def fake_answer(prompt: str) -> str:
    """프롬프트에 들어 있는 첫 번째 근거를 그대로 옮겨 답하는 가짜 LLM."""
    m = re.search(r"\[(P\d{3})\] (.+)", prompt)
    if not m:
        return "자료에서 찾을 수 없습니다."
    return f"{m.group(2)[:80]} [{m.group(1)}]"


def ask(prompt: str, system: str | None = None) -> str:
    """프롬프트를 LLM에 보내고 답 글자를 돌려준다."""
    if system:
        prompt = f"{system}\n\n{prompt}"
    if os.environ.get("FAKE_LLM") == "1":
        return fake_answer(prompt)
    if os.environ.get("LLM_CLI", "claude" if shutil.which("claude") else "codex") == "codex":
        cmd = ["codex", "exec", "--ephemeral", "--sandbox", "read-only",
               "-m", os.getenv("SHOP_CODEX_MODEL", "gpt-6-luna"), "-"]
    else:
        cmd = ["claude", "-p"]
    cmd[0] = shutil.which(cmd[0]) or cmd[0]  # Windows의 claude.cmd 도 찾는다
    result = subprocess.run(cmd, input=prompt, capture_output=True, encoding="utf-8",
                            errors="replace", timeout=180, check=True)
    return result.stdout.strip()
