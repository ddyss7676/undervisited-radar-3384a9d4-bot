import glob
import json
import math
import os


def med(a):
    if not a:
        return 0.0
    b = sorted(a)
    n = len(b)
    return b[n // 2] if n % 2 else (b[n // 2 - 1] + b[n // 2]) / 2


def drift(games):
    vals = []
    for g in games:
        if g["visits"] >= 25000:
            d = g["daily_visits"]
            h = len(d) // 2
            if h:
                vals.append((sum(d[-h:]) / h + 1) / (sum(d[:h]) / h + 1))
    return med(vals) if vals else 1.0


def score(g, week):
    d = g["daily_visits"]
    v = g["visits"]
    age = g["days_since_release"]
    act = d[-min(len(d), max(1, age)):] if age < 14 else d
    last3 = act[-3:]
    med3 = med(last3)
    sust = 0.55 * med3 + 0.45 * min(last3)
    if age <= 2:
        sust = max(sust, d[-1] * 0.8)
    prev = act[-10:-3] if len(act) > 3 else act[:-1]
    prevm = med(prev) if prev else max(1.0, med3)
    growth = max(0.4, min(med3 / max(1.0, prevm), 5.0))
    ys = [math.log(x + 1) for x in act[-10:]]
    slope = 0.0
    if len(ys) >= 2:
        xm = (len(ys) - 1) / 2
        ym = sum(ys) / len(ys)
        den = sum((i - xm) ** 2 for i in range(len(ys)))
        if den:
            slope = sum((i - xm) * (y - ym) for i, y in enumerate(ys)) / den
    fav = min(g["favorites"] / max(1, v), 0.11)
    sess = min(g["avg_session_min"], 24)
    stay = 3.0 * (fav - 0.05) + 0.035 * (sess - 13)
    jump = max(last3) / max(1.0, prevm)
    spike = max(d) / max(1, sum(d))
    pen = 0.0
    if age > 4:
        if jump > 5:
            pen += 0.9 * math.log(jump / 5 + 1)
        if spike > 0.22:
            pen += 4.8 * (spike - 0.22)
        if last3.index(max(last3)) < 2 and last3[-1] < 0.65 * max(last3):
            pen += 0.7
    lm = 3.0 * max(-0.25, min(slope, 0.35)) + 0.9 * math.log(growth)
    lm += 0.5 * stay + 0.5 * (week - 1) - pen
    if age <= 4:
        if age >= 3 and slope < 0:
            lm -= 0.6
        if d[-1] < 120:
            lm -= 0.8
    mult = math.exp(max(-0.9, min(lm, 1.7)))
    s = math.log(max(v + 30 * sust * mult, 1) / 100000)
    if age <= 4 and slope >= 0 and stay > -0.05 and d[-1] >= 150:
        s += 0.25
    if age <= 2 and d[-1] >= 150 and stay > 0.1:
        s += 0.25
    return s


def ranked(games):
    week = drift(games)
    if week < 0.90:
        return []
    if week < 0.985:
        cap, thr = 4, -0.32
    elif week < 1.10:
        cap, thr = 7, -0.62
    else:
        cap, thr = 10, -0.82
    rows = [(score(g, week), g["id"]) for g in games if g["visits"] < 25000]
    rows.sort(reverse=True)
    return [gid for s, gid in rows if s > thr][:cap]


def main():
    os.makedirs("/output", exist_ok=True)
    for path in sorted(glob.glob("/input/*.in")):
        with open(path, encoding="utf-8-sig") as f:
            data = json.load(f)
        name = os.path.basename(path)[:-3] + ".out"
        with open("/output/" + name, "w", encoding="utf-8") as f:
            f.write(json.dumps({"ranked": ranked(data["games"])}, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    main()
