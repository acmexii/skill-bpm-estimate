# uEngine BPM6 견적서 생성 스킬

`BPM 견적 산출 기준표`로 프로세스 구축비를 계산하고, `템플릿-uEngine BPM6 견적서_(업체명).xlsx`를 채워
**`uEngine BPM6 견적서_(업체명).xlsx`** 를 만드는 도구입니다.
ChatGPT, Gemini, Claude 등 **어떤 AI 모델에서도 같은 순서·같은 결과**가 나오도록
대화 지침(`PROMPT.md`)과 계산 스크립트(`bpm_quote.py`)를 분리했습니다.

## 구성
| 파일 | 용도 |
|---|---|
| `PROMPT.md` | 모든 AI 모델 공용 시스템 프롬프트 (5단계 대화, 계산 규칙, 셀 매핑, 수동 계산법) |
| `bpm_quote.py` | 단독 실행 Python 스크립트 (openpyxl). 계산 + 엑셀 채우기 |
| `assets/템플릿-uEngine BPM6 견적서_(업체명).xlsx` | 견적서 템플릿 (기본값으로 자동 사용) |
| `assets/BPM 견적 산출 기준표.xlsx` | 견적 산출 기준표 (기본값으로 자동 사용) |
| `config/default_criteria.json` | 기준표가 없을 때 쓰는 기본 단가·비중 (2026-12 기준표 값) |
| `AGENTS.md`, `GEMINI.md` | Codex·Gemini CLI·Cursor 등 에이전트가 자동으로 읽는 안내 |
| `claude-skill/bpm-estimate/SKILL.md` | Claude 스킬용 래퍼 |
| `tests/` | 반올림·MM·합계 검증 테스트 |

> 템플릿과 기준표는 `assets/`에 들어 있어 별도 준비 없이 바로 쓸 수 있습니다. 고객별 견적서 결과물(xlsx)은 커밋하지 않습니다(`out/`은 .gitignore).

## AI 모델별 사용법
- **ChatGPT (GPTs / 프로젝트)**: `PROMPT.md` 내용을 지침에 붙여 넣고, `bpm_quote.py`와 `assets/`의 두 xlsx를 지식/파일로 올립니다. 코드 인터프리터가 켜져 있으면 스크립트로 계산합니다.
- **Gemini (Gem / Gemini CLI)**: Gem 지침에 `PROMPT.md`를 붙여 넣습니다. Gemini CLI는 저장소 폴더에서 실행하면 `GEMINI.md`를 자동으로 읽습니다.
- **Claude**: `claude-skill/bpm-estimate/`를 스킬로 등록하거나, Claude Code에서 저장소 폴더를 열면 됩니다.
- **기타 에이전트 (Codex, Cursor 등)**: 저장소 폴더에서 실행하면 `AGENTS.md`를 읽고 `PROMPT.md`를 따릅니다.
- 코드 실행이 안 되는 환경에서는 `PROMPT.md`의 "수동 계산" 절차를 단계별로 따릅니다.

## 5단계 진행
| Step | 묻는 내용 | 스크립트 인자 |
|---|---|---|
| ① 업체 정보 | 견적 업체명 | `--company` |
| ② 견적 산출 기준 | 프로세스 난이도(금융/제조/기타), 프로세스 개수, 내부 연계 수, 추가 액티비티 수 | `--level` `--processes` `--links` `--activities` |
| ③ 솔루션 라이선스 | 실서버 코어 수·D/C(%), DR 코어 수·D/C(%) | `--prod-cores` `--prod-dc` `--dr-cores` `--dr-dc` |
| ④ 유지보수 | 유지보수 비율(%) | `--maint-rate` |
| ⑤ 최종 확인·생성 | 요약표 확인 후 xlsx 생성 | — |

- 한 번에 한 Step만 묻고, 진행 바(`[■■□□□] Step 2/5`)와 `■` 제목 양식을 그대로 씁니다.
- 프로세스 구축 D/C(`--build-dc`)는 묻지 않으며 기본 0(엑셀 빈칸)입니다.

## 실행 예
```bash
pip install -r requirements.txt

# 계산만 (템플릿 없이)
python bpm_quote.py --dry-run --company 테스트은행 --level 금융 \
  --processes 100 --links 10 --activities 10 \
  --prod-cores 8 --prod-dc 50 --dr-cores 8 --dr-dc 70 --maint-rate 15

# 견적서 생성 (assets/의 템플릿·기준표 사용 → out/uEngine BPM6 견적서_(테스트은행).xlsx)
python bpm_quote.py \
  --company 테스트은행 --level 금융 --processes 100 --links 10 --activities 10 \
  --prod-cores 8 --prod-dc 50 --dr-cores 8 --dr-dc 70 --maint-rate 15
```
옵션: `--template`·`--criteria`(다른 파일을 쓸 때, 기본은 assets/), `--out-dir`(출력 폴더, 기본 `./out`), `--date YYYY-MM-DD`(기본 오늘·한국 시간), `--json`(에이전트용 JSON 요약), `--build-dc`(구축 D/C%).
예전 인자 이름 `--portal`, `--activity-types`도 그대로 동작합니다.

## 입력 파일
- **템플릿**: `assets/템플릿-uEngine BPM6 견적서_(업체명).xlsx` (시트 `견적서통합`). 라이선스 단가는 템플릿 G15(실서버)·G16(DR) 값을 씁니다.
- **기준표**: `assets/BPM 견적 산출 기준표.xlsx` (Sheet1). 있으면 월단가(B6:D8)·소요 MD(C13:F13)·역할 비중(C14:F16)·HA/프로세스(H14)를 기준표에서 읽습니다.
  파일이 없으면 `config/default_criteria.json`을 씁니다. 단가를 바꿀 때는 assets/의 기준표를 고치면 됩니다.

## 셀 매핑 (시트 `견적서통합`)
| 셀 | 내용 |
|---|---|
| B4 | 작성일 (`작성일 : YYYY년 MM월 DD일`, 오늘) |
| C5 | 업체명 |
| K15 / H15 | 실서버 코어 수 / D/C% |
| K16 / H16 | DR 코어 수 / D/C% |
| G17:19 | 아키텍트 / 모델러 / 개발자 월단가(원) |
| K17:19 | 견적 MM (정수) |
| H17:19 | 구축 D/C% (0이면 빈칸) |
| L·M 15:19 | 가격 / D/C가격 (`ROUNDDOWN(…,-4)`) |
| M21 → M9 | 공급총액 (부가세 별도) |
| E7 | 견적금액 = M9 × 1.1 (부가세 포함) |
| L27 / M27 | 유지보수 비율(%) / 연간 유지보수비 = (M15+M16) × 비율 |

## 계산·반올림 규칙
1. HA = 프로세스 개수 × 15, SA = HA × 20%
2. 소요 MD: HA 0.2MD(하루 5개), SA 0.5MD(하루 2개), 내부 연계 건당 3MD, 추가 액티비티 개당 3MD
3. 역할 MD = Σ(역할 비중 × 항목 MD), 산출 MM = 역할 MD ÷ 21.9
4. **견적 MM은 사사오입 정수** (6.5→7, 6.4→6). 기준표의 소수 MM·T18은 참고값으로만 씁니다. 0이 되면 사용자에게 0/1 여부를 확인합니다.
5. **금액은 모두 만원 단위 절사** (`ROUNDDOWN(x,-4)`)
6. **프로세스 구축 D/C가 0이면 빈칸**
7. 파일명 `uEngine BPM6 견적서_(업체명).xlsx`, **견적일자 = 오늘(한국 시간)**, 템플릿 원본은 덮어쓰지 않음
8. PM 인력·warranty 비용은 제외

## 테스트
```bash
python -m unittest discover -s tests
```
