"""考える力プリントの部品（ふりがな・答えのらん・表・筆算・図）。
データファイル（data/s3_12.py など）から `from parts import *` で使う。
R() を通した文字はぜんぶ SEEN にたまり、build.py がふりがなのない漢字を検査する。"""
import html, re

SEEN = []          # R() を通した元の文字（漢字の検査用）


def R(s):
    """{漢字|よみ} → ふりがな。ほかはそのまま（HTML のエスケープはする）"""
    SEEN.append(s)
    s = html.escape(s).replace("&lt;br&gt;", "<br>")
    return re.sub(r"\{([^|}]+)\|([^}]+)\}", r"<ruby>\1<rt>\2</rt></ruby>", s)


def ans(*cells):
    """こたえのらん。cells は (ことば, たんい) か たんい だけ。例：ans(("三輪車", "台"))"""
    out = []
    for c in cells:
        lab, unit = c if isinstance(c, tuple) else ("こたえ", c)
        out.append(f'<div class="box ab"><span class="bl">{R(lab)}</span><span class="unit">{R(unit)}</span></div>')
    return f'<div class="ans">{"".join(out)}</div>'


def shiki():
    return '<div class="ans"><div class="box sk"><span class="bl">しき</span></div></div>'


def boxes(labels):
    """1番〜4番 のような、名前を書く箱のならび"""
    return '<div class="order">' + "".join(f'<div class="ob"><div class="ol">{R(l)}</div><div class="obx"></div></div>' for l in labels) + '</div>'


def maru(rows, cols):
    """○×の表（行＝人、列＝もの）"""
    h = '<table class="mt"><tr><th></th>' + "".join(f"<th>{R(c)}</th>" for c in cols) + "</tr>"
    for r in rows:
        h += f"<tr><th>{R(r)}</th>" + "<td></td>" * len(cols) + "</tr>"
    return h + "</table>"


def table(head, rows, wide=False):
    """書きこむ表。head は1行目、rows は行のリスト。"" は空らん（書きこむところ）"""
    h = f'<table class="tt{" wide" if wide else ""}"><tr>' + "".join(f"<th>{R(c)}</th>" for c in head) + "</tr>"
    for r in rows:
        h += "<tr>" + "".join(f'<td{"" if c != "" else " class=e"}>{R(str(c)) if c != "" else ""}</td>' for c in r) + "</tr>"
    return h + "</table>"


def hissan(rows):
    """筆算。rows は文字列のリスト（同じ長さ）。1文字目は記号（＋ − × かスペース）、□ は空らん。
    いちばん下の行がこたえで、その上に線を引く。"""
    out = '<table class="hs">'
    for i, r in enumerate(rows):
        cls = ' class="res"' if i == len(rows) - 1 else ""
        cells = []
        for j, ch in enumerate(r):
            if ch == "□":
                cells.append('<td><span class="hb"></span></td>')
            elif ch == " ":
                cells.append("<td></td>")
            else:
                cells.append(f'<td{" class=op" if j == 0 else ""}>{ch}</td>')
        out += f"<tr{cls}>" + "".join(cells) + "</tr>"
    return out + "</table>"


def zu(h=30, label="図や{表|ひょう}をかいて考えよう"):
    return f'<div class="zu" style="height:{h}mm"><span>{R(label)}</span></div>'


def row(*parts):
    return '<div class="row">' + "".join(f"<div>{p}</div>" for p in parts) + "</div>"


# ---------------------------------------------------------------- 図（SVG）
S = 'stroke="#333" stroke-width="1.4" fill="none"'


def tri_split(n, w=150, h=110):
    """大きな三角形の頂点から底辺へ n-1 本の線を引いた図"""
    ax, ay, y = w / 2, 6, h - 6
    xs = [8 + (w - 16) * i / n for i in range(n + 1)]
    lines = "".join(f'<line x1="{ax}" y1="{ay}" x2="{x}" y2="{y}" {S}/>' for x in xs[1:-1])
    return f'<svg width="{w * .38:.0f}mm" viewBox="0 0 {w} {h}"><polygon points="{ax},{ay} {xs[0]},{y} {xs[-1]},{y}" {S}/>{lines}</svg>'


def strip(n, s=26):
    """正方形を横に n こならべた図"""
    w = n * s + 4
    rects = "".join(f'<rect x="{2 + i * s}" y="2" width="{s}" height="{s}" {S}/>' for i in range(n))
    return f'<svg width="{w * .45:.0f}mm" viewBox="0 0 {w} {s + 4}">{rects}</svg>'


def grid(cw, ch, s=34, circles=True):
    """道の図（横 cw 区画 × たて ch 区画）。A＝左下、B＝右上。交差点に書きこむ○"""
    W, H = cw * s + 40, ch * s + 40
    ox, oy = 20, 20
    g = "".join(f'<line x1="{ox}" y1="{oy + j * s}" x2="{ox + cw * s}" y2="{oy + j * s}" stroke="#555" stroke-width="3"/>' for j in range(ch + 1))
    g += "".join(f'<line x1="{ox + i * s}" y1="{oy}" x2="{ox + i * s}" y2="{oy + ch * s}" stroke="#555" stroke-width="3"/>' for i in range(cw + 1))
    if circles:
        g += "".join(f'<circle cx="{ox + i * s}" cy="{oy + j * s}" r="9" fill="#fff" stroke="#999" stroke-width="1"/>'
                     for i in range(cw + 1) for j in range(ch + 1))
    g += f'<text x="{ox - 16}" y="{oy + ch * s + 16}" font-size="13" font-weight="bold">A</text>'
    g += f'<text x="{ox + cw * s + 6}" y="{oy - 6}" font-size="13" font-weight="bold">B</text>'
    return f'<svg width="{W * .42:.0f}mm" viewBox="0 0 {W} {H}">{g}</svg>'


def ohajiki(levels=(1, 2, 3), r=5):
    """おはじきの三角形を、だんの数ごとに横にならべた図"""
    out, x0 = "", 6
    for n in levels:
        for row_ in range(n):
            for k in range(row_ + 1):
                cx = x0 + (n - 1 - row_) * r * 1.15 + k * r * 2.3 + r
                cy = 6 + row_ * r * 2.1 + r
                out += f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="#9cc7dc" stroke="#2f6f8f"/>'
        out += f'<text x="{x0 + n * r * 1.15 - 6:.0f}" y="{6 + 3 * r * 2.1 + 14:.0f}" font-size="9">{n}だん</text>'
        x0 += n * r * 2.3 + 22
    return f'<svg width="{x0 * .62:.0f}mm" viewBox="0 0 {x0} {6 + 3 * 2.1 * r + 20:.0f}">{out}</svg>'


def matches(counts=(1, 2, 3), s=18):
    """マッチぼうで正方形をつなげた図"""
    out, x0 = "", 6
    for n in counts:
        for i in range(n):
            x = x0 + i * s
            out += f'<rect x="{x}" y="6" width="{s}" height="{s}" fill="none" stroke="#b5651d" stroke-width="2.5"/>'
        out += f'<text x="{x0}" y="{s + 20}" font-size="8">{n}こ</text>'
        x0 += n * s + 16
    return f'<svg width="{x0 * .55:.0f}mm" viewBox="0 0 {x0} {s + 24}">{out}</svg>'


def tables_chairs(counts=(1, 2, 3), s=16):
    """正方形のテーブルをつなげて、まわりにイスをおいた図"""
    out, x0 = "", 8
    for n in counts:
        y = 14
        for i in range(n):
            out += f'<rect x="{x0 + i * s}" y="{y}" width="{s}" height="{s}" fill="#f3e3c3" stroke="#8a6d3b"/>'
            out += f'<circle cx="{x0 + i * s + s / 2}" cy="{y - 6}" r="4" fill="#2f6f8f"/><circle cx="{x0 + i * s + s / 2}" cy="{y + s + 6}" r="4" fill="#2f6f8f"/>'
        out += f'<circle cx="{x0 - 6}" cy="{y + s / 2}" r="4" fill="#2f6f8f"/><circle cx="{x0 + n * s + 6}" cy="{y + s / 2}" r="4" fill="#2f6f8f"/>'
        out += f'<text x="{x0}" y="{y + s + 22}" font-size="8">{n}台</text>'
        x0 += n * s + 26
    return f'<svg width="{x0 * .55:.0f}mm" viewBox="0 0 {x0} {s + 42}">{out}</svg>'
