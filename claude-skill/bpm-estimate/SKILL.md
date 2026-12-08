---
name: bpm-estimate
description: "BPM 견적 산출 기준표로 프로세스 구축비를 계산하고 uEngine BPM6 견적서 템플릿에 업체명·솔루션 라이선스·유지보수비를 채워 업체별 BPM 견적서 xlsx를 만들 때 사용. 예: BPM 견적서 만들어줘"
---

# BPM 견적서 작성 (Claude 스킬 래퍼)

대화 절차·계산 규칙·셀 매핑은 저장소 루트의 `PROMPT.md`가 원본이다. 그 지침을 그대로 따른다.
계산과 파일 생성은 저장소의 `bpm_quote.py`로 한다(`pip install openpyxl`).

## Claude에서만 추가로 할 일
- 파일: 저장소 `assets/`의 템플릿·기준표가 기본이다. 사용자 PC에 더 최신 파일이 있으면(사용자에게 묻지 않고) 연결된 폴더에서 `템플릿-uEngine BPM6 견적서_(업체명).xlsx`와 `BPM 견적 산출 기준표.xlsx`를 찾는다.
  템플릿이 없으면 예전 이름 `(업체명)견적_uEngine6.xlsx`도 찾는다. 없으면 업로드를 요청한다.
- 스크립트는 작업 폴더 밖에 두고 `python3 -I bpm_quote.py ...`로 실행한다.
- 가능하면 LibreOffice로 재계산(`soffice --headless --convert-to xlsx`)해 M9·E7·M27 값이 스크립트 요약과 같은지 확인한다.
- 결과 파일을 템플릿과 같은 폴더에 저장하고 대화에도 첨부한다.
