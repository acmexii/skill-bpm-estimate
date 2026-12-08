# uEngine BPM6 견적서 생성 스킬

`BPM 견적 산출 기준표`로 프로세스 구축비를 계산하고, 견적서 템플릿을 채워
**`uEngine BPM6 견적서_(업체명).xlsx`** 를 만드는 스킬입니다.
[Agent Skills 표준](https://agentskills.io/specification) 폴더 구조를 따르며,
Claude, ChatGPT, Gemini 등 **어떤 AI 모델에서도 같은 순서·같은 결과**가 나오도록 지침과 계산 스크립트를 분리했습니다.

## 폴더 구조
```
skill-bpm-estimate/
├── bpm-estimate/                 # ← 스킬 본체 (이 폴더를 그대로 설치/업로드)
│   ├── SKILL.md                  # 지침: 5단계 대화, 규칙, 실행 방법 (모든 모델 공용)
│   ├── scripts/
│   │   ├── bpm_quote.py          # 계산 + 엑셀 채우기 (Python, openpyxl)
│   │   └── requirements.txt
│   ├── references/
│   │   ├── CALCULATION.md        # 계산식·반올림·수동 계산 절차
│   │   └── CELL_MAPPING.md       # 템플릿 셀 매핑
│   └── assets/
│       ├── 템플릿-uEngine BPM6 견적서_(업체명).xlsx
│       ├── BPM 견적 산출 기준표.xlsx
│       └── default_criteria.json # 기준표가 없을 때 쓰는 기본값
├── AGENTS.md / GEMINI.md         # Codex·Gemini CLI·Cursor 등이 자동으로 읽는 안내
├── tests/                        # 계산 검증 테스트
└── README.md
```

## AI 모델별 사용법
| 모델 | 방법 |
|---|---|
| **Claude** (claude.ai, Claude Code) | `bpm-estimate/` 폴더를 zip으로 묶어 스킬로 업로드하거나, `~/.claude/skills/bpm-estimate/`에 복사 |
| **ChatGPT** (GPTs / 프로젝트) | `SKILL.md` 본문(--- 아래)을 지침에 붙여 넣고, `scripts/bpm_quote.py`, `references/*.md`, `assets/`의 파일을 지식/파일로 업로드. 코드 인터프리터 켜기 |
| **Gemini** (Gem / Gemini CLI) | Gem 지침에 `SKILL.md` 본문을 붙여 넣고 파일 업로드. Gemini CLI는 저장소 폴더에서 실행하면 `GEMINI.md`를 자동으로 읽음 |
| **기타 에이전트** (Codex, Cursor 등) | 저장소 폴더에서 실행하면 `AGENTS.md`를 읽고 `bpm-estimate/SKILL.md`를 따름 |

코드 실행이 안 되는 환경에서는 `references/CALCULATION.md`의 수동 계산 절차를 따릅니다.

## 5단계 진행
| Step | 묻는 내용 | 스크립트 인자 |
|---|---|---|
| ① 업체 정보 | 견적 업체명 | `--company` |
| ② 견적 산출 기준 | 프로세스 난이도(금융/제조/기타), 프로세스 개수, 내부 연계 수, 추가 액티비티 수 | `--level` `--processes` `--links` `--activities` |
| ③ 솔루션 라이선스 | 실서버 코어 수·D/C(%), DR 코어 수·D/C(%) | `--prod-cores` `--prod-dc` `--dr-cores` `--dr-dc` |
| ④ 유지보수 | 유지보수 비율(%) | `--maint-rate` |
| ⑤ 최종 확인·생성 | 요약표 확인 후 xlsx 생성 | — |

한 번에 한 Step만 묻고, 진행 바(`[■■□□□] Step 2/5`)와 `■` 제목 양식을 그대로 씁니다.
프로세스 구축 D/C(`--build-dc`)는 묻지 않으며 기본 0(엑셀 빈칸)입니다.

## 직접 실행
```bash
cd bpm-estimate
pip install -r scripts/requirements.txt

# 계산만
python scripts/bpm_quote.py --dry-run --company 테스트은행 --level 금융 \
  --processes 100 --links 10 --activities 10 \
  --prod-cores 8 --prod-dc 50 --dr-cores 8 --dr-dc 70 --maint-rate 15

# 견적서 생성 → out/uEngine BPM6 견적서_(테스트은행).xlsx
python scripts/bpm_quote.py --company 테스트은행 --level 금융 \
  --processes 100 --links 10 --activities 10 \
  --prod-cores 8 --prod-dc 50 --dr-cores 8 --dr-dc 70 --maint-rate 15
```
옵션: `--template`·`--criteria`(다른 파일 사용, 기본은 `assets/`), `--out-dir`(기본 `./out`),
`--date YYYY-MM-DD`(기본 오늘·한국 시간), `--json`(JSON 요약), `--build-dc`(구축 D/C%).
예전 인자 이름 `--portal`, `--activity-types`도 동작합니다.

## 핵심 규칙
1. **견적 MM은 사사오입 정수** (6.5→7, 6.4→6). 기준표의 소수 MM·T18은 참고값. 0이 되면 사용자에게 0/1 여부 확인
2. **금액은 모두 만원 단위 절사** (`ROUNDDOWN(x,-4)`)
3. **프로세스 구축 D/C가 0이면 빈칸**
4. 파일명 `uEngine BPM6 견적서_(업체명).xlsx`, **견적일자 = 오늘(한국 시간)**, 템플릿 원본은 덮어쓰지 않음
5. 공급총액(M9, 부가세 별도) → 견적금액(E7 = M9×1.1), 유지보수(M27) = (실서버+DR D/C가격) × 비율
6. PM 인력·warranty 비용 제외

자세한 계산식은 [CALCULATION.md](bpm-estimate/references/CALCULATION.md), 셀 위치는 [CELL_MAPPING.md](bpm-estimate/references/CELL_MAPPING.md)를 보세요.
단가를 바꾸려면 `assets/BPM 견적 산출 기준표.xlsx`를 수정하면 됩니다.

## 테스트
```bash
python -m unittest discover -s tests
```
