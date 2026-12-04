import json, math, os
from statistics import median

def act(g):
    d = [float(x) for x in g.get("daily_visits", [])]
    age = int(g.get("days_since_release", len(d)) or len(d))
    if 0 < age < len(d):
        d = d[-age:]
    while d and d[0] == 0:
        d = d[1:]
    return d

def med(xs, default=0.0):
    return median(xs) if xs else default

def drift(games):
    rs = []
    for g in games:
        if g.get("visits", 0) >= 25000:
            d = act(g)
            if len(d) >= 6:
                h = len(d) // 2
                a, b = med(d[:h]), med(d[-h:])
                if a > 0:
                    rs.append(b / a)
    return med(rs, 1.0)

def slope(d):
    xs = [math.log(x + 1.0) for x in d[-10:]]
    n = len(xs)
    if n < 3:
        return 0.0
    mx = (n - 1) / 2.0
    my = sum(xs) / n
    den = sum((i - mx) ** 2 for i in range(n))
    return sum((i - mx) * (x - my) for i, x in enumerate(xs)) / den if den else 0.0

def score(g):
    d = act(g)
    if not d:
        return -9.0
    v = float(g.get("visits", 0))
    last3 = d[-3:]
    recent = med(last3)
    base = 0.55 * recent + 0.45 * min(last3)
    prior = med(d[-10:-3]) if len(d) > 3 else base
    grow = math.log(min(5.0, max(0.4, recent / max(prior, 1.0))))
    sl = slope(d)
    fav = min(float(g.get("favorites", 0)) / max(v, 1.0), 0.11)
    ses = min(float(g.get("avg_session_min", 0) or 0), 24.0)
    stay = min(1.5, max(0.55, 0.72 + 2.6 * (fav - 0.05) + 0.03 * (ses - 13.0)))
    eff = sl * 1.05 + (stay - 1.0) * 0.035 + grow * 0.03
    eff = min(0.10, max(-0.06, eff))
    if abs(eff) < 1e-9:
        proj = v + base * stay * 30.0
    else:
        proj = v + base * stay * (math.exp(eff * 30.0) - 1.0) / (math.exp(eff) - 1.0)
    s = math.log(max(proj, 1.0) / 100000.0) + 0.5 * grow + 2.6 * sl
    age = int(g.get("days_since_release", 99) or 99)
    peak = max(d)
    if age > 4 and peak > 0:
        share = peak / max(sum(d), 1.0)
        if share > 0.22:
            s -= (share - 0.22) * 3.2
        jump = max(last3) / max(prior, 1.0)
        if jump > 5.0:
            s -= 0.7 * math.log(jump / 5.0 + 1.0)
        if max(last3) != last3[-1] and last3[-1] < 0.65 * max(last3):
            s -= 0.5
    if age <= 4 and grow > 0.25 and stay > 0.85:
        s += 0.12
    return s

def solve(snap):
    games = snap.get("games", [])
    dr = drift(games)
    if dr < 0.90:
        return []
    if dr < 1.00:
        cap, thr = 4, -0.30
    elif dr < 1.12:
        cap, thr = 7, -0.58
    else:
        cap, thr = 10, -0.80
    cand = []
    for g in games:
        if g.get("visits", 0) < 25000:
            s = score(g)
            if s > thr:
                cand.append((s, str(g.get("id"))))
    cand.sort(key=lambda t: (-t[0], t[1]))
    return [i for _, i in cand[:cap]]

def main():
    os.makedirs("/output", exist_ok=True)
    for name in sorted(os.listdir("/input")):
        if not name.endswith(".in"):
            continue
        with open(os.path.join("/input", name), encoding="utf-8-sig") as f:
            snap = json.load(f)
        out = os.path.join("/output", name[:-3] + ".out")
        with open(out, "w", encoding="utf-8") as f:
            f.write(json.dumps({"ranked": solve(snap)}))

if __name__ == "__main__":
    main()
