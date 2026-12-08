# AGENTS.md

이 저장소는 uEngine BPM6 견적서 작성 스킬(Agent Skills 표준 형식)입니다.
BPM 견적 요청을 받으면 어떤 에이전트(Codex, Gemini CLI, Cursor, Claude Code 등)든
[bpm-estimate/SKILL.md](bpm-estimate/SKILL.md)의 지침을 그대로 따르고, 계산은 `bpm-estimate/scripts/bpm_quote.py`로 합니다.

- 설치: `pip install -r bpm-estimate/scripts/requirements.txt`
- 테스트: `python -m unittest discover -s tests`
- 템플릿·기준표: `bpm-estimate/assets/` (스크립트 기본값). 고객별 결과물(`out/`)은 커밋하지 않습니다.
