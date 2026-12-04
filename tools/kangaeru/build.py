"""考える力（思考力）のプリントを作る。

使い方（リポジトリのいちばん上で）:
    python3 tools/kangaeru/verify.py          # 先に答えを全部調べて確かめる
    python3 tools/kangaeru/build.py s3 12     # 小3・12月

- 中身は tools/kangaeru/data/{学年}_{月}.py。部品（答えのらん・表・筆算・図）は parts.py。
- 出力：pdf/{学年}_kc_{月2けた}_{番号2けた}.pdf（1枚ずつ）と pdf/{学年}_kc_{月2けた}_ans.pdf（こたえと考え方）
- data/library-{学年}.json の、考える力（series "kc"）のその月を書きかえる。
- ふりがなの決まり・字・印刷のしくみは、よんでけいさん（tools/yondekeisan/build.py）と同じものを使う。
"""
import datetime, importlib.util, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("yk", ROOT / "tools" / "yondekeisan" / "build.py")
yk = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(yk)
import parts

CIRC = yk.CIRC


def load(gid, month):
    parts.SEEN.clear()
    p = HERE / "data" / f"{gid}_{month}.py"
    spec = importlib.util.spec_from_file_location(p.stem, p)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def check(gid, m):
    ok = set(yk.ALLOWED[gid])
    kan = re.compile(r"[一-鿿]")
    texts = list(parts.SEEN) + [m.THEME] + [s["title"] for s in m.SHEETS] + [s["hint"] for s in m.SHEETS]
    errs = []
    for t in texts:
        bad = [c for c in kan.findall(re.sub(r"\{[^}]*\}", "", re.sub(r"<[^>]*>", "", t))) if c not in ok]
        if bad:
            errs.append(f"ふりがなのない漢字「{''.join(bad)}」… {yk.plain(t)[:30]}")
    for i, s in enumerate(m.SHEETS, 1):
        if len(s["answers"]) != len(s["probs"]):
            errs.append(f"{i}枚目：問題とこたえの数が合わない")
    return errs


CSS = """
@import url('file://%(font)s/600.css');
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Klee One', 'Noto Sans CJK JP', sans-serif; font-weight: 600; color: #222; }
.page { width: 210mm; height: 297mm; padding: 11mm 13mm 9mm; display: flex; flex-direction: column; page-break-after: always; }
.head { display: flex; align-items: flex-end; justify-content: space-between; border-bottom: 1.2mm solid #4a7f3a; padding-bottom: 2mm; }
.series { font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.4mm; color: #4a7f3a; letter-spacing: .3mm; }
.title { font-size: 8.5mm; line-height: 1.25; margin-top: 1mm; }
.title rt { font-size: 2.6mm; }
.name { display: flex; gap: 2mm; align-items: center; font-size: 3.6mm; }
.name .box { border: .35mm solid #555; border-radius: 1.5mm; height: 10mm; width: 48mm; }
.hint { margin-top: 4mm; border: .4mm solid #4a7f3a; background: #eef6ea; border-radius: 3mm; padding: 2.4mm 4mm; font-size: 4.3mm; line-height: 1.75; display: flex; gap: 3mm; align-items: flex-start; }
.hint .lab { flex: 0 0 auto; font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.3mm; background: #4a7f3a; color: #fff; padding: .6mm 2.5mm; border-radius: 5mm; margin-top: .6mm; }
rt { font-size: 2.2mm; }
.probs { margin-top: 4mm; display: flex; flex-direction: column; justify-content: space-evenly; flex: 1; gap: 3mm; font-size: 4.6mm; }
.qrow { display: flex; gap: 2.5mm; }
.num { flex: 0 0 auto; width: 8mm; height: 8mm; border-radius: 50%%; background: #4a7f3a; color: #fff; font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 4mm; display: flex; align-items: center; justify-content: center; margin-top: .5mm; }
.qbody { flex: 1; display: flex; flex-direction: column; gap: 2.2mm; }
.qtext { line-height: 1.85; }
.row { display: flex; gap: 6mm; align-items: center; flex-wrap: wrap; }
.ans { display: flex; gap: 3mm; flex-wrap: wrap; }
.row .ans { flex-direction: column; }
.box { border: .35mm solid #555; border-radius: 1.5mm; display: flex; align-items: center; height: 12mm; }
.box.ab { min-width: 46mm; }
.box.sk { width: 100%%; }
.box .bl { font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.2mm; color: #fff; background: #777; align-self: stretch; display: flex; align-items: center; padding: 0 2mm; border-radius: 1.2mm 0 0 1.2mm; white-space: nowrap; }
.box .bl rt { font-size: 1.8mm; }
.box .unit { margin-left: auto; padding: 0 3mm 0 14mm; }
.order { display: flex; gap: 2.5mm; }
.ob { text-align: center; }
.ol { font-size: 3.6mm; margin-bottom: 1mm; }
.obx { width: 28mm; height: 12mm; border: .35mm solid #555; border-radius: 1.5mm; }
table.mt, table.tt { border-collapse: collapse; font-size: 3.9mm; }
table.mt th, table.mt td, table.tt th, table.tt td { border: .3mm solid #666; text-align: center; padding: 1mm 2mm; }
table.mt td { width: 14mm; height: 10mm; }
table.mt th { background: #f2f2f2; }
table.tt th { background: #f2f2f2; font-weight: 600; }
table.tt td { min-width: 11mm; height: 9mm; }
table.tt.wide td:first-child, table.tt tr td:first-child { background: #f2f2f2; white-space: nowrap; }
table.tt td.e { background: #fff; }
table.hs { border-collapse: collapse; font-size: 8mm; font-family: 'Noto Sans CJK JP'; font-weight: 500; }
table.hs td { width: 11mm; height: 12mm; text-align: center; vertical-align: middle; padding: 0; }
table.hs td.op { font-size: 6mm; }
table.hs tr.res td { border-top: .6mm solid #222; }
.hb { display: inline-block; width: 9mm; height: 10mm; border: .5mm solid #4a7f3a; border-radius: 1mm; vertical-align: middle; background: #fff; }
.zu { border: .35mm dashed #999; border-radius: 2mm; position: relative; flex: none; width: 100%%; }
.row .zu { flex: 1; width: auto; min-width: 60mm; }
.zu span { position: absolute; top: 1mm; left: 2mm; font-size: 3mm; color: #888; }
.zu rt { font-size: 1.6mm; }
.foot { margin-top: 3mm; border-top: .3mm dashed #999; padding-top: 2.5mm; display: flex; justify-content: space-between; align-items: center; font-size: 3.6mm; }
.foot .rate span { border: .3mm solid #999; border-radius: 5mm; padding: .5mm 3mm; margin-left: 2mm; }
svg text { font-family: 'Noto Sans CJK JP'; }
"""


def sheet_html(gid, m, i, sh):
    p = [f'<div class="page"><div class="head"><div>',
         f'<div class="series">考える力　{m.GRADE}　{m.MONTH}月　{CIRC[i]}</div>',
         f'<div class="title">{parts.R(sh["title"])}</div></div>',
         '<div class="name">名前<div class="box"></div></div></div>',
         f'<div class="hint"><span class="lab">考え方のヒント</span><span>{parts.R(sh["hint"])}</span></div>',
         '<div class="probs">']
    for j, q in enumerate(sh["probs"]):
        p.append(f'<div class="qrow"><div class="num">{j + 1}</div><div class="qbody"><div class="qtext">{parts.R(q["text"])}</div>{"".join(q["body"])}</div></div>')
    p.append('</div><div class="foot"><div>かかった時間（　　　）分</div><div class="rate">どうだった？<span>かんたん</span><span>ちょうど いい</span><span>むずかしい</span></div></div></div>')
    return "".join(p)


ANS_CSS = """
@page { size: A4; margin: 11mm 12mm; }
body { font-family: 'Noto Sans CJK JP', sans-serif; font-size: 3mm; color: #222; }
h1 { font-size: 5.2mm; margin: 0 0 3mm; color: #4a7f3a; }
table { width: 100%; border-collapse: collapse; }
th, td { border: .3mm solid #999; padding: 1.2mm 1.8mm; vertical-align: top; text-align: left; line-height: 1.55; }
th { background: #eef6ea; }
td.n { text-align: center; font-weight: 700; white-space: nowrap; }
.red { color: #c62828; font-weight: 700; }
tr { page-break-inside: avoid; }
"""


def answers_html(m):
    rows = []
    for i, sh in enumerate(m.SHEETS):
        for j, a in enumerate(sh["answers"]):
            first = f'<td class="n" rowspan="{len(sh["answers"])}">{CIRC[i]}</td><td rowspan="{len(sh["answers"])}">{yk.plain(sh["title"])}</td>' if j == 0 else ""
            rows.append(f'<tr>{first}<td class="n">{j + 1}</td><td class="red">{yk.ruby(a["a"], keep=False)}</td><td>{yk.ruby(a["how"], keep=False).replace("&lt;br&gt;", "<br>")}</td></tr>')
    return (f'<html><head><meta charset="utf-8"><style>{ANS_CSS}</style></head><body>'
            f'<h1>考える力　{m.GRADE}　{m.MONTH}月「{yk.plain(m.THEME)}」　こたえと考え方</h1>'
            '<table><colgroup><col style="width:8mm"><col style="width:30mm"><col style="width:7mm"><col style="width:45mm"><col></colgroup>'
            '<tr><th></th><th>プリント</th><th></th><th>こたえ</th><th>考え方（説明するときに）</th></tr>' + "".join(rows) + "</table></body></html>")


def main(gid, month):
    m = load(gid, month)
    errs = check(gid, m)
    if errs:
        print("\n".join(errs)); sys.exit("検査で止まりました（上を直してから、もう一度）")
    yk.ensure_font()
    from playwright.sync_api import sync_playwright
    out = ROOT / "tools" / "out"; out.mkdir(parents=True, exist_ok=True)
    mm = f"{int(month):02d}"
    doc = (f'<html><head><meta charset="utf-8"><style>{CSS % {"font": yk.FONT}}</style></head><body>'
           + "".join(sheet_html(gid, m, i, s) for i, s in enumerate(m.SHEETS)) + "</body></html>")
    (out / f"{gid}_kc_{mm}.html").write_text(doc, encoding="utf-8")
    (out / f"{gid}_kc_{mm}_ans.html").write_text(answers_html(m), encoding="utf-8")
    files = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page()
        pg.goto(f"file://{out}/{gid}_kc_{mm}.html"); pg.wait_for_timeout(800)
        for i in range(len(m.SHEETS)):
            f = f"{gid}_kc_{mm}_{i + 1:02d}.pdf"
            pg.pdf(path=str(ROOT / "pdf" / f), prefer_css_page_size=True, print_background=True, page_ranges=str(i + 1))
            files.append(f)
        pg.goto(f"file://{out}/{gid}_kc_{mm}_ans.html"); pg.wait_for_timeout(500)
        ans = f"{gid}_kc_{mm}_ans.pdf"
        pg.pdf(path=str(ROOT / "pdf" / ans), prefer_css_page_size=True, print_background=True)
        # 1ページに入っているか（はみ出していたら知らせる）
        pg.goto(f"file://{out}/{gid}_kc_{mm}.html"); pg.wait_for_timeout(500)
        over = pg.evaluate("[...document.querySelectorAll('.page')].map((p,i)=>p.scrollHeight>p.clientHeight+2?i+1:0).filter(Boolean)")
        b.close()
    if over:
        print("はみ出しているプリント：", over)
    pages = lambda f: int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(ROOT / "pdf" / f)], capture_output=True, text=True).stdout).group(1))
    lp = ROOT / "data" / f"library-{gid}.json"
    lib = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else {"items": []}
    keep = [x for x in lib["items"] if not (x.get("series") == "kc" and x.get("month") == int(month))]
    new = [{"file": f, "series": "kc", "month": int(month), "no": i + 1, "title": f"{CIRC[i]} {yk.plain(sh['title'])}", "pages": pages(f)}
           for i, (f, sh) in enumerate(zip(files, m.SHEETS))]
    new.append({"file": ans, "series": "kc", "month": int(month), "title": f"{m.MONTH}月のこたえと考え方", "pages": pages(ans), "ans": True})
    items = keep + new
    order = {"yk": 0, "kc": 1}
    items.sort(key=lambda x: (order.get(x.get("series"), 9), (x["month"] + 8) % 12, x.get("ans", False), x.get("no", 0)))
    lp.write_text(json.dumps({"updated": datetime.date.today().isoformat(), "items": items}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{yk.GRADES[gid]} {month}月 考える力：{len(files)}枚＋こたえ（{pages(ans)}ページ）→ pdf/、{lp.relative_to(ROOT)} を更新")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in yk.GRADES:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
