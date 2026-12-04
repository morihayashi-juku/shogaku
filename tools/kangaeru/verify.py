"""考える力 小3・12月（おためし）の答えを、全部の場合を調べて確かめる。
答えが1つだけになっているか（なっていなければ問題がこわれている）を見る。
    python3 tools/kangaeru/verify.py
"""
from itertools import permutations, product
from math import comb

ok = True


def check(name, got, want):
    global ok
    mark = "OK " if got == want else "NG "
    if got != want:
        ok = False
    print(f"{mark}{name}: {got}" + ("" if got == want else f"  ← 答え {want}"))


# ① ならび方
sols = [p for p in permutations(["あおい", "かいと", "さくら", "だいち"])
        if p.index("だいち") == 3 and p.index("あおい") != 0
        and p.index("かいと") == p.index("あおい") + 1 and p.index("さくら") < p.index("かいと")]
check("①-1 かけっこ", sols, [("さくら", "あおい", "かいと", "だいち")])
sols = [p for p in permutations(["れん", "ゆい", "はると", "そうた", "みお"])
        if p.index("れん") == 0 and p.index("ゆい") == 2 and abs(p.index("はると") - p.index("ゆい")) == 2
        and p.index("そうた") > p.index("みお")]
check("①-2 5人の列", sols, [("れん", "みお", "ゆい", "そうた", "はると")])

# ② ○×表
sols = [dict(zip(["ひな", "りく", "そら"], p)) for p in permutations(["りんご", "みかん", "ぶどう"])
        if p[0] != "りんご" and p[1] not in ("みかん", "ぶどう") and p[2] != "ぶどう"]
check("②-1 くだもの", sols, [{"ひな": "ぶどう", "りく": "りんご", "そら": "みかん"}])
sols = [dict(zip(["ここな", "あゆむ", "まこと", "ななみ"], p)) for p in permutations(["ピアノ", "水泳", "サッカー", "習字"])
        if p[0] == "習字" and p[1] not in ("水泳", "ピアノ") and p[2] != "ピアノ" and p[3] != "サッカー"]
check("②-2 ならいごと", sols, [{"ここな": "習字", "あゆむ": "サッカー", "まこと": "水泳", "ななみ": "ピアノ"}])

# ③④ 虫食い算（□は0〜9、いちばん上のけたは0でない）
D = range(10)
check("③-1 3□＋□5＝82", [(a, b) for a, b in product(D, D) if b > 0 and 30 + a + 10 * b + 5 == 82], [(7, 4)])
check("③-1 2□6＋□4□＝613", [(a, b, c) for a, b, c in product(D, D, D) if b > 0 and 206 + 10 * a + 100 * b + 40 + c == 613], [(6, 3, 7)])
check("③-2 □04－1□7＝35□", [(a, b, c) for a, b, c in product(D, D, D) if a > 0 and (100 * a + 4) - (107 + 10 * b) == 350 + c], [(5, 4, 7)])
check("④-1 □7×□＝148", [(a, b) for a, b in product(D, D) if a > 0 and (10 * a + 7) * b == 148], [(3, 4)])
check("④-1 556＋3□8＝904", [a for a in D if 556 + 308 + 10 * a == 904], [4])
check("④-2 □□×6＝27□（ちがう数字）", [(a, b, c) for a, b, c in product(D, D, D)
                                     if a > 0 and (10 * a + b) * 6 == 270 + c and len({a, b, c}) == 3], [(4, 5, 0)])

# ⑤⑥ 表を使って（つるかめ算）
check("⑤-1 三りん車", [y for y in range(7) if 2 * (6 - y) + 3 * y == 15], [3])
check("⑤-2 ガム", [y for y in range(8) if 50 * (7 - y) + 80 * y == 440], [3])
check("⑥-1 ウサギ", [y for y in range(9) if 2 * (8 - y) + 4 * y == 22], [3])
check("⑥-2 ペン", [y for y in range(11) if 60 * (10 - y) + 90 * y == 720], [4])

# ⑦⑧ きまり
tri = lambda n: n * (n + 1) // 2
check("⑦-1 おはじき 4だん・6だん", (tri(4), tri(6)), (10, 21))
check("⑦-1 表 1〜3だん", [tri(n) for n in (1, 2, 3)], [1, 3, 6])
stick = lambda n: 3 * n + 1
check("⑦-2 マッチ 5こ・10こ", (stick(5), stick(10)), (16, 31))
check("⑦-2 表 1〜3こ", [stick(n) for n in (1, 2, 3)], [4, 7, 10])
chair = lambda n: 2 * n + 2
check("⑧-1 テーブル 6台・20人", (chair(6), [n for n in range(1, 30) if chair(n) == 20]), (14, [9]))
check("⑧-2 10番目", 2 + 3 * 9, 29)

# ⑨⑩ 間の数
check("⑨-1 20mに4mおき（両はし）", 20 // 4 + 1, 6)
check("⑨-2 電柱7本・30m", (7 - 1) * 30, 180)
check("⑩-1 池48m・6mおき", 48 // 6, 8)
check("⑩-2 1mを10cmずつ：回・分", (100 // 10 - 1, (100 // 10 - 1) * 2), (9, 18))

# ⑪⑫ もれなく数える
# 三角形：頂点から底辺へ線を引いて底辺を3つに分けた図 → 底辺の点4つから2つえらぶ
pts = 4
check("⑪-1 三角形", sum(1 for i in range(pts) for j in range(i + 1, pts)), comb(4, 2))
check("⑪-1 三角形の数", comb(4, 2), 6)
check("⑪-2 四角形（1×4）", sum(1 for i in range(5) for j in range(i + 1, 5)), 10)


def paths(w, h):
    t = [[1] * (w + 1) for _ in range(h + 1)]
    for y in range(1, h + 1):
        for x in range(1, w + 1):
            t[y][x] = t[y - 1][x] + t[y][x - 1]
    return t[h][w]


check("⑫-1 道順 2×2", paths(2, 2), 6)
check("⑫-2 道順 3×2", paths(3, 2), 10)

print("\nぜんぶ OK" if ok else "\nNG があります")
