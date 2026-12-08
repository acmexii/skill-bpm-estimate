#!/usr/bin/env python3
"""uEngine BPM6 견적서 생성기 (모델 무관 / 단독 실행 가능)

BPM 견적 산출 기준표로 프로세스 구축비를 계산하고,
`템플릿-uEngine BPM6 견적서_(업체명).xlsx` 템플릿을 채워
`uEngine BPM6 견적서_(업체명).xlsx` 를 만든다.

- 템플릿 없이 `--dry-run` 으로 계산 결과만 볼 수 있다.
- `--json` 을 주면 요약을 JSON 한 덩어리로 출력한다(AI 에이전트용).
- 필요 패키지: openpyxl  (pip install openpyxl)
"""
import argparse
import datetime
import json
import math
import os
import sys

try:
    from zoneinfo import ZoneInfo
    KST = ZoneInfo("Asia/Seoul")
except Exception:  # pragma: no cover
    KST = datetime.timezone(datetime.timedelta(hours=9))

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # scripts/ 의 상위
ASSETS = os.path.join(SKILL_ROOT, "assets")
DEFAULT_CONFIG = os.path.join(ASSETS, "default_criteria.json")
DEFAULT_TEMPLATE = os.path.join(ASSETS, "템플릿-uEngine BPM6 견적서_(업체명).xlsx")
DEFAULT_CRITERIA = os.path.join(ASSETS, "BPM 견적 산출 기준표.xlsx")
LEVELS = {"금융": 1, "제조": 2, "기타": 3, "1": 1, "2": 2, "3": 3}
ROLES = ("아키텍트", "모델러", "개발자")


def trunc_10k(v):
    """만원 단위 절사 (엑셀 ROUNDDOWN(v,-4) 과 동일)."""
    return math.floor(v / 10000 + 1e-9) * 10000


def half_up(v):
    """사사오입 반올림: 6.5→7, 6.4→6 (파이썬 round()의 은행가 반올림을 쓰지 않는다)."""
    return int(math.floor(v + 0.5 + 1e-9))


def parse_level(s):
    s = str(s).strip()
    if s not in LEVELS:
        raise argparse.ArgumentTypeError("난이도는 금융/제조/기타 또는 1/2/3")
    return LEVELS[s]


def load_config(path=DEFAULT_CONFIG):
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return {
        "rates": {int(k): tuple(v) for k, v in raw["rates_manwon_per_month"].items()},
        "md": tuple(raw["md"]),
        "share": tuple(tuple(r) for r in raw["share"]),
        "ha_per_process": raw["ha_per_process"],
        "sa_ratio": raw["sa_ratio"],
        "days_per_month": raw["days_per_month"],
        "license_unit_won": raw["license_unit_won"],
    }


def load_criteria(path, base):
    """BPM 견적 산출 기준표.xlsx 값으로 기본값을 덮어쓴다."""
    import openpyxl
    c = dict(base)
    ws = openpyxl.load_workbook(path, data_only=False).active
    num = lambda a: float(ws[a].value)
    c["rates"] = {lv: tuple(num(f"{col}{r}") for r in (6, 7, 8))
                  for lv, col in ((1, "B"), (2, "C"), (3, "D"))}
    c["md"] = tuple(num(f"{col}13") for col in "CDEF")
    c["share"] = tuple(tuple(num(f"{col}{r}") for col in "CDEF") for r in (14, 15, 16))
    c["ha_per_process"] = num("H14")
    return c


def calc_build(c, level, processes, links, activities):
    """기준표 수식(I12~L23, O14~T18) 재현."""
    ha = processes * c["ha_per_process"]               # I12
    sa = ha * c["sa_ratio"]                            # J12
    md = (ha * c["md"][0], sa * c["md"][1],            # I13~L13
          links * c["md"][2], activities * c["md"][3])
    roles = []
    for i, name in enumerate(ROLES):
        role_md = sum(s * m for s, m in zip(c["share"][i], md))
        monthly = c["rates"][level][i]                 # 만원/월
        mm = role_md / c["days_per_month"]
        roles.append({"role": name, "md": role_md, "mm": mm, "mm_int": half_up(mm),
                      "unit_won": int(monthly * 10000),
                      "cost_manwon": role_md * monthly / c["days_per_month"]})
    total_md = sum(md)
    return {"ha": ha, "sa": sa, "total_md": total_md,
            "total_mm": total_md / c["days_per_month"], "roles": roles,
            "t18_manwon": sum(r["cost_manwon"] for r in roles)}


def summarize(a, b, prod_unit, dr_unit, d, out):
    lic = lambda unit, n, dc: trunc_10k(unit * n * (100 - dc) / 100)
    prod = lic(prod_unit, a.prod_cores, a.prod_dc)
    dr = lic(dr_unit, a.dr_cores, a.dr_dc)
    rows = []
    for r in b["roles"]:
        rows.append({
            "role": r["role"], "unit_won": r["unit_won"], "mm_calc": round(r["mm"], 4),
            "mm_quote": r["mm_int"],
            "price_won": trunc_10k(r["unit_won"] * r["mm_int"]),
            "dc_price_won": trunc_10k(r["unit_won"] * r["mm_int"] * (100 - a.build_dc) / 100),
            "warn_zero": r["mm_int"] == 0 and r["md"] > 0,
        })
    build = sum(r["dc_price_won"] for r in rows)
    total = prod + dr + build
    return {
        "output_file": out, "date": d.isoformat(), "company": a.company,
        "ha": b["ha"], "sa": b["sa"], "total_md": round(b["total_md"], 4),
        "total_mm": round(b["total_mm"], 4), "t18_manwon": round(b["t18_manwon"], 1),
        "build_rows": rows, "build_dc_price_won": build,
        "prod_dc_price_won": prod, "dr_dc_price_won": dr,
        "supply_total_won": total,                 # M9 (부가세 별도)
        "quote_total_vat_won": round(total * 1.1),  # E7 (부가세 포함)
        "maint_rate": a.maint_rate,
        "maint_won": trunc_10k((prod + dr) * a.maint_rate / 100),  # M27 (연간)
    }


def fill_template(a, b, d, out):
    import openpyxl
    wb = openpyxl.load_workbook(a.template)
    ws = wb["견적서통합"] if "견적서통합" in wb.sheetnames else wb.active
    ws["B4"] = f"작성일 : {d.year}년 {d.month:02d}월 {d.day:02d}일"
    ws["C5"] = a.company
    ws["K15"], ws["H15"] = a.prod_cores, a.prod_dc
    ws["K16"], ws["H16"] = a.dr_cores, a.dr_dc
    for r in (15, 16):
        ws[f"L{r}"] = f"=ROUNDDOWN(G{r}*K{r},-4)"
        ws[f"M{r}"] = f"=ROUNDDOWN(G{r}*K{r}*(100-H{r})/100,-4)"
    for r, role in zip((17, 18, 19), b["roles"]):
        ws[f"G{r}"] = role["unit_won"]
        ws[f"K{r}"] = role["mm_int"]                         # 정수 MM
        ws[f"H{r}"] = a.build_dc if a.build_dc else None     # D/C 0 → 빈칸
        ws[f"L{r}"] = f"=ROUNDDOWN(G{r}*K{r},-4)"
        ws[f"M{r}"] = f"=ROUNDDOWN(G{r}*K{r}*(100-N(H{r}))/100,-4)"
        ws[f"K{r}"].number_format = "#,##0_);[Red]\\(#,##0\\)"
        ws[f"H{r}"].number_format = ws["H15"].number_format
    ws["M21"] = "=SUM(M15:M19)"
    ws["M9"] = "=M21"
    ws["E7"] = "=M9*1.1"
    ws["L27"] = a.maint_rate
    ws["M27"] = "=ROUNDDOWN(SUM(M15:M16)*L27/100,-4)"
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    wb.save(out)
    return ws["G15"].value, ws["G16"].value


def print_text(s):
    w = lambda v: f"{v:,.0f}원"
    print(f"출력 파일: {s['output_file'] or '(dry-run: 파일 생성 안 함)'}")
    print(f"견적 업체명: {s['company']} / 견적일자: {s['date']}")
    print(f"HA {s['ha']:.0f}개, SA {s['sa']:.0f}개, 총 {s['total_md']:.1f}MD / {s['total_mm']:.2f}MM")
    for r in s["build_rows"]:
        print(f"  {r['role']}: 단가 {w(r['unit_won'])} x {r['mm_quote']}MM "
              f"(산출 {r['mm_calc']:.2f}MM 반올림) = D/C가격 {w(r['dc_price_won'])}")
        if r["warn_zero"]:
            print(f"  ※ 경고: {r['role']} MM이 0.5 미만이라 0으로 반올림됨. 사용자에게 0/1 여부 확인")
    print(f"T18 총 개발비용(기준표 참고, 소수 MM): {s['t18_manwon']:,.1f}만원")
    print(f"실서버 D/C가격(M15): {w(s['prod_dc_price_won'])}")
    print(f"DR D/C가격(M16): {w(s['dr_dc_price_won'])}")
    print(f"프로세스 구축 D/C가격(M17:M19): {w(s['build_dc_price_won'])}")
    print(f"공급총액 M9 (부가세 별도): {w(s['supply_total_won'])}")
    print(f"견적금액 E7 (부가세 포함): {w(s['quote_total_vat_won'])}")
    print(f"제품 유지보수비 M27 ({s['maint_rate']:g}%/년): {w(s['maint_won'])}")


def build_parser():
    p = argparse.ArgumentParser(description="uEngine BPM6 견적서 생성기")
    p.add_argument("--template", default=DEFAULT_TEMPLATE,
                   help="견적서 템플릿 (기본: assets/템플릿-uEngine BPM6 견적서_(업체명).xlsx)")
    p.add_argument("--criteria", default=DEFAULT_CRITERIA,
                   help="BPM 견적 산출 기준표 (기본: assets/BPM 견적 산출 기준표.xlsx, 없으면 assets/default_criteria.json)")
    p.add_argument("--config", default=DEFAULT_CONFIG, help="기본값 JSON (기본: assets/default_criteria.json)")
    p.add_argument("--out-dir", default="out", help="출력 폴더 (기본: ./out)")
    p.add_argument("--company", required=True, help="Step1 견적 업체명")
    p.add_argument("--level", type=parse_level, required=True, help="Step2 난이도: 금융/제조/기타 또는 1/2/3")
    p.add_argument("--processes", type=float, required=True, help="Step2 프로세스 개수 (기준표 H12)")
    p.add_argument("--links", "--portal", dest="links", type=float, required=True,
                   help="Step2 내부 연계 수 (기준표 K12)")
    p.add_argument("--activities", "--activity-types", dest="activities", type=float, required=True,
                   help="Step2 추가 액티비티 수 (기준표 L12)")
    p.add_argument("--build-dc", type=float, default=0, help="프로세스 구축 D/C%% (기본 0 → 빈칸)")
    p.add_argument("--prod-cores", type=float, required=True, help="Step3 실서버 코어 수")
    p.add_argument("--prod-dc", type=float, required=True, help="Step3 실서버 D/C%%")
    p.add_argument("--dr-cores", type=float, required=True, help="Step3 DR 코어 수 (없으면 0)")
    p.add_argument("--dr-dc", type=float, required=True, help="Step3 DR D/C%%")
    p.add_argument("--maint-rate", type=float, required=True, help="Step4 유지보수 비율%%")
    p.add_argument("--date", help="YYYY-MM-DD (기본: 오늘, 한국 시간)")
    p.add_argument("--dry-run", action="store_true", help="파일을 만들지 않고 계산만")
    p.add_argument("--json", action="store_true", help="요약을 JSON으로 출력")
    return p


def validate(p, a):
    for name in ("processes", "links", "activities", "prod_cores", "dr_cores", "maint_rate"):
        if getattr(a, name) < 0:
            p.error(f"--{name.replace('_', '-')} 는 0 이상이어야 합니다")
    for name in ("prod_dc", "dr_dc", "build_dc"):
        if not 0 <= getattr(a, name) <= 100:
            p.error(f"--{name.replace('_', '-')} 는 0~100 이어야 합니다")
    if not a.dry_run and not os.path.exists(a.template):
        p.error(f"템플릿 파일이 없습니다: {a.template} (계산만 하려면 --dry-run)")


def main(argv=None):
    p = build_parser()
    a = p.parse_args(argv)
    validate(p, a)
    a.company = a.company.strip()

    c = load_config(a.config)
    if a.criteria and os.path.exists(a.criteria):
        c = load_criteria(a.criteria, c)
    elif a.criteria and a.criteria != DEFAULT_CRITERIA:
        p.error(f"기준표 파일이 없습니다: {a.criteria}")
    b = calc_build(c, a.level, a.processes, a.links, a.activities)
    d = datetime.date.fromisoformat(a.date) if a.date else datetime.datetime.now(KST).date()

    prod_unit, dr_unit = c["license_unit_won"]["prod"], c["license_unit_won"]["dr"]
    out = None
    if not a.dry_run:
        out = os.path.join(a.out_dir, f"uEngine BPM6 견적서_({a.company}).xlsx")
        if os.path.abspath(out) == os.path.abspath(a.template):
            p.error("출력 파일이 템플릿과 같습니다. --out-dir 을 바꾸세요")
        prod_unit, dr_unit = fill_template(a, b, d, out)  # 템플릿 단가(G15/G16)가 우선

    s = summarize(a, b, prod_unit, dr_unit, d, out)
    if a.json:
        json.dump(s, sys.stdout, ensure_ascii=False, indent=2)
        print()
    else:
        print_text(s)
    return s


if __name__ == "__main__":
    main()
