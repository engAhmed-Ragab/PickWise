from random import Random
from statistics import mean, stdev

def play(policy, seed):
    rng = Random(seed)
    prev = [0, 0]                # 0 = A, 1 = B
    q = [0.5, 0.5]              # belief that the other picks A
    for t in range(1, 301):
        rush = 101 <= t <= 200
        b = 22 if rush else 6
        k = 2 if rush and policy == "transfer" else 0
        pick = []
        for i in range(2):
            u, v, w = rng.random(), rng.random(), rng.random()
            a_score = 2*q[i] + (8+k)*(1-q[i])
            b_score = (b-k)*q[i] + (b/2-2)*(1-q[i])
            if policy == "greedy":
                a = int(rush)
            elif policy == "uniform":
                a = int(u >= 0.5)
            elif policy == "nash":
                a = int(rush or u >= 7/11)
            elif policy == "split":
                a = i
            else:
                best = int(b_score > a_score)
                a = prev[i] if v < 0.35 else best
                if w < 0.04:
                    a = int(u >= 0.5)
            pick.append(a)
        x, y = pick
        for i in range(2):
            q[i] = 0.8*q[i] + 0.2*(pick[1-i] == 0)
        prev = pick
        same = int(x == y)
        total = ([8, b][x] - 4) if same else (8 + b)
        yield t, 2-same, same, total

for p in ("greedy", "uniform", "nash", "adaptive", "transfer", "split"):
    runs = [list(play(p, seed)) for seed in range(30)]
    for start in (0, 100, 200):
        rows = [r[start:start+100] for r in runs]
        jobs = [mean(z[1] for z in r) for r in rows]
        score = mean(z[3] for r in rows for z in r)
        print(p, start+1, round(mean(jobs), 4), round(stdev(jobs), 4),
              round(100*(2-mean(jobs)), 2), round(score, 3))
