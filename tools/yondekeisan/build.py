"""よんでけいさん（国語×算数）のプリントを作る。

使い方（リポジトリのいちばん上で）:
    python3 tools/yondekeisan/build.py s1 12      # 小1・12月
    python3 tools/yondekeisan/build.py s2 12      # 小2・12月

- 中身は tools/yondekeisan/data/{学年}_{月}.py（例 s1_12.py）に書く。
- 出力：pdf/{学年}_yk_{月2けた}_{番号2けた}.pdf（1枚ずつ）と pdf/{学年}_yk_{月2けた}_ans.pdf（こたえ1枚）
- data/library-{学年}.json の、その月の項目を書きかえる（ほかの月はそのまま）。
- 先に検査する：計算の答え、小1は漢字なし、小2以上は前の学年までの漢字以外にふりがなが付いているか。
"""
import datetime, html, importlib.util, json, re, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
FONT = Path("/tmp/klee/package")          # Klee One（教科書に近い手書き風の字）。なければ npm から取ってくる
CIRC = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳"
GRADES = {"s1": "小1", "s2": "小2", "s3": "小3", "s4": "小4", "s5": "小5", "s6": "小6"}

# 学年ごとに習う漢字（学習指導要領の配当表）。その学年より前の漢字は、ふりがななしで使ってよい
K1 = "一右雨円王音下火花貝学気九休玉金空月犬見五口校左三山子四糸字耳七車手十出女小上森人水正生青夕石赤千川先早草足村大男竹中虫町天田土二日入年白八百文木本名目立力林六"
K2 = ("引羽雲園遠何科夏家歌画回会海絵外角楽活間丸岩顔汽記帰弓牛魚京強教近兄形計元言原戸古午後語工公広交光考行高黄合谷国黒今才細作算止市矢姉思紙寺自時室社弱首秋週春書少場色食心新親図数西声星晴切雪船線前組走多太体台地池知茶昼長鳥朝直通弟店点電刀冬当東答頭同道読内南肉馬売買麦半番父風分聞米歩母方北毎妹万明鳴毛門夜野友用曜来里理話")
K3 = ("悪安暗医委意育員院飲運泳駅央横屋温化荷界開階寒感漢館岸起期客究急級宮球去橋業曲局銀区苦具君係軽血決研県庫湖向幸港号根祭皿仕死使始指歯詩次事持式実写者主守取酒受州拾終習集住重宿所暑助昭消商章勝乗植申身神真深進世整昔全相送想息速族他打対待代第題炭短談着注柱丁帳調追定庭笛鉄転都度投豆島湯登等動童農波配倍箱畑発反坂板皮悲美鼻筆氷表秒病品負部服福物平返勉放味命面問役薬由油有遊予羊洋葉陽様落流旅両緑礼列練路和")
# 小5以上を作るときは K4… を足して、ALLOWED に入れる
ALLOWED = {"s1": "", "s2": K1, "s3": K1 + K2, "s4": K1 + K2 + K3}


def ruby(s, keep=True):
    s = html.escape(s)
    return re.sub(r"\{([^|}]+)\|([^}]+)\}", (r"<ruby>\1<rt>\2</rt></ruby>" if keep else r"\1"), s)


def plain(s):
    s = re.sub(r"\[\[(.+?):(\d+)\]\]", r"\1", s)
    return re.sub(r"\{([^|}]+)\|[^}]*\}", r"\1", s)


def story_html(s):
    """本文：ふりがな＋傍線。[[これ:1]] → 「これ」に傍線と①。改行で段落を分ける"""
    paras = []
    for para in s.split("\n"):
        h = ruby(para)
        h = re.sub(r"\[\[(.+?):(\d+)\]\]", lambda mm: f'<span class="bs">{mm.group(1)}</span><span class="bn">{CIRC[int(mm.group(2)) - 1]}</span>', h)
        paras.append(f"<p>{h}</p>")
    return "".join(paras)


def load(gid, month):
    p = HERE / "data" / f"{gid}_{month}.py"
    spec = importlib.util.spec_from_file_location(p.stem, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def calc_ok(shiki, ans):
    """しき（「3×4＝12」「45÷6＝7あまり3」「32.6＋24.8＝57.4」）を検算する。ans は数か、あまりのときは文字列"""
    from decimal import Decimal
    expr, rhs = shiki.split("＝")
    py = expr.replace("＋", "+").replace("－", "-").replace("×", "*").replace("÷", "/").replace("（", "(").replace("）", ")")
    py = re.sub(r"\d+(?:\.\d+)?", lambda mm: f"Decimal('{mm.group()}')", py)
    if "あまり" in rhs:
        a, b = expr.split("÷"); qq, r = rhs.split("あまり")
        a, b, qq, r = int(a), int(b), int(qq), int(r)
        return a // b == qq and a % b == r and 0 <= r < b
    v = eval(py)
    return v == Decimal(rhs) == Decimal(str(ans))


def check(gid, m):
    errs = []
    if gid not in ALLOWED:
        errs.append(f"{gid} の漢字表（ALLOWED）がまだありません。build.py に足してください")
        return errs
    ok = set(ALLOWED[gid])
    kan = re.compile(r"[一-鿿]")
    for i, sh in enumerate(m.SHEETS, 1):
        texts = [sh["title"], sh["story"]]
        if sh["quiz"]:
            texts += [sh["quiz"][0], *sh["quiz"][1]]
            if not 0 <= sh["quiz"][2] < len(sh["quiz"][1]):
                errs.append(f"{i}枚目：クイズの正解の番号がおかしい")
        for q in sh["qs"]:
            texts += [x for x in q[1:] if isinstance(x, str)]
            if q[0] == "calc" and not calc_ok(q[2], q[3]):
                errs.append(f"{i}枚目：{q[2]} とこたえ {q[3]} が合わない")
        marks = {int(n) for n in re.findall(r"\[\[.+?:(\d+)\]\]", sh["story"])}
        asked = {CIRC.index(c) + 1 for q in sh["qs"] for c in re.findall(r"線(?:\|[^}]*\})?([①-⑳])", q[1])}
        if asked - marks:
            errs.append(f"{i}枚目：問題の線{''.join(CIRC[n - 1] for n in sorted(asked - marks))}が本文にない（[[ことば:番号]] を本文に入れる）")
        for t in texts:
            bad = [c for c in kan.findall(re.sub(r"\{[^}]*\}", "", t)) if c not in ok]
            if bad:
                errs.append(f"{i}枚目：ふりがなのない漢字「{''.join(bad)}」… {plain(t)[:24]}")
    return errs


CSS = """
@import url('file://%(font)s/600.css');
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: 'Klee One', 'Noto Sans CJK JP', sans-serif; font-weight: 600; color: #222; }
.page { width: 210mm; height: 297mm; padding: 11mm 13mm 9mm; display: flex; flex-direction: column; page-break-after: always; }
.head { display: flex; align-items: flex-end; justify-content: space-between; border-bottom: 1.2mm solid #2f6f8f; padding-bottom: 2mm; }
.series { font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.4mm; color: #2f6f8f; letter-spacing: .3mm; }
.series rt { font-size: 1.8mm; }
.title { font-size: 9mm; line-height: 1.25; margin-top: 1mm; }
.title rt { font-size: 2.6mm; }
.name { display: flex; gap: 2mm; align-items: center; font-size: 3.6mm; }
.name .box { border: .35mm solid #555; border-radius: 1.5mm; height: 10mm; width: 48mm; }
.quiz { margin-top: 4mm; border: .4mm solid #d9a520; background: #fff8e1; border-radius: 3mm; padding: 2.2mm 4mm; font-size: 4.6mm; display: flex; align-items: center; flex-wrap: wrap; gap: 1.5mm 4mm; }
.quiz .lab { font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.3mm; background: #d9a520; color: #fff; padding: .6mm 2.5mm; border-radius: 5mm; }
.quiz .q { flex: 1 1 auto; }
.quiz .hint { font-size: 3.2mm; color: #8a6d00; }
.quiz .choices { display: flex; gap: 4mm; }
.quiz .ch { border: .3mm dashed #b08000; border-radius: 6mm; padding: .6mm 4mm; background: #fff; }
.quiz rt, .qtext rt, .story rt { font-size: 2.3mm; }
.story { margin-top: 5mm; border: .5mm solid #2f6f8f; border-radius: 3mm; padding: 4mm 5mm 3.5mm; position: relative; }
.story .lab { position: absolute; top: -3mm; left: 5mm; background: #fff; padding: 0 2mm; font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.3mm; color: #2f6f8f; }
.story p { margin: 0; text-indent: 1em; }
.story p + p { margin-top: .35em; }
.bs { text-decoration: underline; text-decoration-thickness: .35mm; text-underline-offset: .3em; }
.bn { font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: .72em; margin-left: .08em; }
.qs { margin-top: 5mm; display: flex; flex-direction: column; justify-content: space-evenly; flex: 1; }
.qrow { display: flex; gap: 2.5mm; }
.num { flex: 0 0 auto; width: 8mm; height: 8mm; border-radius: 50%%; background: #2f6f8f; color: #fff; font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 4mm; display: flex; align-items: center; justify-content: center; margin-top: .5mm; }
.qbody { flex: 1; }
.qtext { line-height: 1.7; }
.ans { display: flex; gap: 3mm; margin-top: 2mm; }
.box { border: .35mm solid #555; border-radius: 1.5mm; display: flex; align-items: center; }
.box .bl { font-family: 'Noto Sans CJK JP'; font-weight: 700; font-size: 3.2mm; color: #fff; background: #777; align-self: stretch; display: flex; align-items: center; padding: 0 2mm; border-radius: 1.2mm 0 0 1.2mm; }
.box .unit { margin-left: auto; padding-right: 3mm; }
.foot { margin-top: 3mm; border-top: .3mm dashed #999; padding-top: 2.5mm; display: flex; justify-content: space-between; align-items: center; font-size: 3.6mm; }
.foot .rate span { border: .3mm solid #999; border-radius: 5mm; padding: .5mm 3mm; margin-left: 2mm; }
.foot rt { font-size: 2mm; }
"""


def sheet_html(gid, m, i, sh):
    s1 = gid == "s1"
    L = lambda a, b: a if s1 else b
    hi = gid not in ("s1", "s2")            # 小3以上：前・読・時間などはふりがななし
    R = lambda k, y: k if hi else f"<ruby>{k}<rt>{y}</rt></ruby>"
    month = L(f"{m.MONTH}がつ", f"{m.MONTH}月")
    # 本文の字・行間・問題の字・こたえ欄の高さ（学年が上がるほど文章が長いので少しずつ小さく）
    fs, lh, qfs, boxh = {"s1": ("6.3mm", "2.0", "5.4mm", "18mm"), "s2": ("5.6mm", "2.15", "5mm", "17mm"),
                         "s3": ("5.1mm", "2.1", "4.7mm", "15mm")}.get(gid, ("4.8mm", "2.05", "4.5mm", "14mm"))
    wrap = "word-break: keep-all; overflow-wrap: anywhere;" if s1 else ""
    p = [f'<div class="page" style="{wrap}"><div class="head"><div>',
         f'<div class="series">よんで けいさん　{m.GRADE}　{month}「{ruby(m.THEME)}」　{CIRC[i]}</div>',
         f'<div class="title">{ruby(sh["title"])}</div></div>',
         f'<div class="name">{L("なまえ", "名" + R("前", "まえ"))}<div class="box"></div></div></div>']
    if sh["quiz"]:
        q, chs, _ = sh["quiz"]
        lab = L("まえの クイズ", R("前", "まえ") + "のクイズ")
        hint = L("（ただしい ほうに ○）", "（正しいほうに○）")
        p.append(f'<div class="quiz"><span class="lab">{lab}</span><span class="q">{ruby(q)}<span class="hint">{hint}</span></span>'
                 f'<span class="choices">{"".join(f"<span class=ch>{ruby(c)}</span>" for c in chs)}</span></div>')
    else:
        msg = L("きょうから スタート！ さいごまで よんでから、もんだいを とこう。",
                "きょうからスタート！　さいごまで" + R("読", "よ") + "んでから、" + ("問題をとこう。" if hi else "もんだいをとこう。"))
        p.append(f'<div class="quiz"><span class="lab">はじめに</span><span class="q">{msg}</span></div>')
    lab = L("よんで みよう", R("読", "よ") + "んでみよう")
    p.append(f'<div class="story" style="font-size:{fs}; line-height:{lh}"><span class="lab">{lab}</span>{story_html(sh["story"])}</div>')
    p.append(f'<div class="qs" style="font-size:{qfs}">')
    for j, q in enumerate(sh["qs"]):
        p.append(f'<div class="qrow"><div class="num">{j + 1}</div><div class="qbody"><div class="qtext">{ruby(q[1])}</div><div class="ans">')
        if q[0] == "text":
            p.append(f'<div class="box" style="height:{boxh}; width:100%"><span class="bl">こたえ</span></div>')
        else:
            p.append(f'<div class="box" style="height:{boxh}; flex:1.6"><span class="bl">しき</span></div>'
                     f'<div class="box" style="height:{boxh}; flex:1"><span class="bl">こたえ</span><span class="unit">{ruby(q[4])}</span></div>')
        p.append('</div></div></div>')
    p.append('</div>')
    t = L("かかった じかん（　　　）ふん", "かかった" + R("時", "じ") + R("間", "かん") + "（　　　）" + R("分", "ふん"))
    p.append(f'<div class="foot"><div>{t}</div><div class="rate">どうだった？<span>かんたん</span><span>ちょうど いい</span><span>むずかしい</span></div></div></div>')
    return "".join(p)


ANS_CSS = """
@page { size: A4; margin: 12mm; }
body { font-family: 'Noto Sans CJK JP', sans-serif; font-size: 2.9mm; color: #222; }
h1 { font-size: 5.5mm; margin: 0 0 3mm; color: #2f6f8f; }
table { width: 100%; border-collapse: collapse; }
th, td { border: .3mm solid #999; padding: 1mm 1.6mm; vertical-align: top; text-align: left; }
th { background: #e8f1f5; font-size: 3.2mm; }
td.n { text-align: center; font-weight: 700; }
.red { color: #c62828; font-weight: 700; }
p.note { font-size: 3mm; color: #555; margin-top: 3mm; }
"""


def answers_html(m):
    rows = []
    for i, sh in enumerate(m.SHEETS):
        quiz = "—" if not sh["quiz"] else ruby(sh["quiz"][1][sh["quiz"][2]], keep=False)
        cells = []
        for q in sh["qs"]:
            if q[0] == "text":
                cells.append(f'<span class="red">{ruby(q[2], keep=False)}</span>')
            else:
                cells.append(f'<span style="white-space:nowrap">{ruby(q[2], keep=False)}</span><br><span class="red">{ruby(str(q[3]), keep=False)}{ruby(q[4], keep=False)}</span>')
        rows.append(f'<tr><td class="n">{CIRC[i]}</td><td>{ruby(sh["title"], keep=False)}</td><td class="red">{quiz}</td>'
                    + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
    return (f'<html><head><meta charset="utf-8"><style>{ANS_CSS}</style></head><body>'
            f'<h1>よんで けいさん　{m.GRADE}　{m.MONTH}月「{ruby(m.THEME, keep=False)}」　こたえ</h1>'
            '<table><colgroup><col style="width:7mm"><col style="width:30mm"><col style="width:27mm"><col><col style="width:30mm"><col style="width:26mm"></colgroup>'
            '<tr><th></th><th>テーマ</th><th>前のクイズ</th><th>1</th><th>2</th><th>3</th></tr>' + "".join(rows) + '</table>'
            '<p class="note">1の書きぬき問題は、意味が合っていれば正解にしてください。</p></body></html>')


def ensure_font():
    if (FONT / "600.css").exists():
        return
    FONT.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run("npm pack @fontsource/klee-one --silent && tar xzf fontsource-klee-one-*.tgz", shell=True, cwd=FONT.parent, check=True)


def main(gid, month):
    m = load(gid, month)
    errs = check(gid, m)
    if errs:
        print("\n".join(errs)); sys.exit("検査で止まりました（上を直してから、もう一度）")
    ensure_font()
    from playwright.sync_api import sync_playwright
    out = ROOT / "tools" / "out"; out.mkdir(parents=True, exist_ok=True)
    mm = f"{int(month):02d}"
    sheets = (f'<html><head><meta charset="utf-8"><style>{CSS % {"font": FONT}}</style></head><body>'
              + "".join(sheet_html(gid, m, i, s) for i, s in enumerate(m.SHEETS)) + "</body></html>")
    (out / f"{gid}_{mm}.html").write_text(sheets, encoding="utf-8")
    (out / f"{gid}_{mm}_ans.html").write_text(answers_html(m), encoding="utf-8")
    files = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page()
        pg.goto(f"file://{out}/{gid}_{mm}.html"); pg.wait_for_timeout(800)
        for i in range(len(m.SHEETS)):
            f = f"{gid}_yk_{mm}_{i + 1:02d}.pdf"
            pg.pdf(path=str(ROOT / "pdf" / f), prefer_css_page_size=True, print_background=True, page_ranges=str(i + 1))
            files.append(f)
        pg.goto(f"file://{out}/{gid}_{mm}_ans.html"); pg.wait_for_timeout(500)
        ans = f"{gid}_yk_{mm}_ans.pdf"
        pg.pdf(path=str(ROOT / "pdf" / ans), prefer_css_page_size=True, print_background=True)
        b.close()
    # ページ数（こたえは1ページに収まっているか）
    pages = lambda f: int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(ROOT / "pdf" / f)], capture_output=True, text=True).stdout).group(1))
    # library-{学年}.json のその月を書きかえる
    lp = ROOT / "data" / f"library-{gid}.json"
    lib = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else {"items": []}
    keep = [x for x in lib["items"] if not (x.get("series") == "yk" and x.get("month") == int(month))]
    new = [{"file": f, "series": "yk", "month": int(month), "no": i + 1, "title": f"{CIRC[i]} {plain(sh['title'])}", "pages": pages(f)}
           for i, (f, sh) in enumerate(zip(files, m.SHEETS))]
    new.append({"file": ans, "series": "yk", "month": int(month), "title": f"{m.MONTH}月のこたえ", "pages": pages(ans), "ans": True})
    lib["items"] = sorted(keep + new, key=lambda x: (((x["month"] + 8) % 12), x.get("ans", False), x.get("no", 0)))
    lib["updated"] = datetime.date.today().isoformat()
    lib = {"updated": lib["updated"], "items": lib["items"]}
    lp.write_text(json.dumps(lib, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{GRADES[gid]} {month}月：{len(files)}枚＋こたえ（{pages(ans)}ページ）→ pdf/、{lp.relative_to(ROOT)} を更新")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in GRADES:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
