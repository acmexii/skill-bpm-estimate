# AGENTS.md

이 저장소는 uEngine BPM6 견적서 작성 도구입니다. 어떤 에이전트(Codex, Gemini CLI, Cursor, Claude Code 등)든 BPM 견적 요청을 받으면
[PROMPT.md](PROMPT.md)의 지침을 그대로 따르고, 계산은 `bpm_quote.py`로 합니다.

- 설치: `pip install -r requirements.txt`
- 테스트: `python -m unittest discover -s tests`
- 고객 견적서·템플릿·기준표(xlsx)는 저장소에 커밋하지 않습니다.
