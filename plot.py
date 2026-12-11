"""results/raw/*.csv -> results/fig/*.png, results/summary.csv

python -m bench.plot
"""
import csv
import math
import os
import statistics as st
import sys
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from src.draw import render  # noqa: E402
from src.methods import LABELS, METHODS  # noqa: E402

RAW = os.path.join(ROOT, "results", "raw")
FIG = os.path.join(ROOT, "results", "fig")
COLORS = {"backtrack": "#2F6FDE", "prim": "#E0832B", "kruskal": "#2E9E6A"}
MARK = {"backtrack": "o", "prim": "s", "kruskal": "^"}
ORDER = ["backtrack", "prim", "kruskal"]


def setup_font():
    have = {f.name for f in font_manager.fontManager.ttflist}
    for name in ["Malgun Gothic", "AppleGothic", "Apple SD Gothic Neo", "NanumGothic",
                 "Noto Sans CJK KR", "Noto Sans CJK JP", "Noto Sans KR"]:
        if name in have:
            plt.rcParams["font.family"] = name
            break
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.grid": True,
                         "grid.alpha": 0.3, "font.size": 10})


def load(name):
    with open(os.path.join(RAW, name)) as f:
        return list(csv.DictReader(f))


def q3(xs):
    xs = sorted(xs)
    qs = st.quantiles(xs, n=4, method="inclusive") if len(xs) > 1 else [xs[0]] * 3
    return qs[0], st.median(xs), qs[2]


def group(rows, keys, val):
    g = defaultdict(list)
    for r in rows:
        g[tuple(r[k] for k in keys)].append(float(r[val]))
    return g


def slope(xs, ys):
    if len(xs) < 2:  # --quick 처럼 점이 부족하면 전체 구간 사용
        return float("nan")
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx, my = st.mean(lx), st.mean(ly)
    return sum((a - mx) * (b - my) for a, b in zip(lx, ly)) / sum((a - mx) ** 2 for a in lx)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)
    print("  ->", name)


def fig_mazes():
    for name in ORDER:
        m = METHODS[name](24, 24, 7)
        render(m, os.path.join(FIG, f"maze_{name}.png"), cell=16, wall=2)
    print("  -> maze_*.png")


def fig_time(summary):
    rows = load("main_time.csv")
    g = group(rows, ("method", "V"), "ms")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for name in ORDER:
        Vs = sorted({int(V) for (mm, V) in g if mm == name})
        lo, med, hi = zip(*[q3(g[(name, str(V))]) for V in Vs])
        k = slope(Vs[2:], med[2:])  # n>=64 에서 기울기
        summary.setdefault(name, {})["time_slope"] = k
        for V, a, b, c in zip(Vs, lo, med, hi):
            summary[name][f"ms_V{V}"] = b
        axes[0].errorbar(Vs, med, yerr=[[b - a for a, b in zip(lo, med)], [c - b for b, c in zip(med, hi)]],
                         marker=MARK[name], ms=4, capsize=3, color=COLORS[name],
                         label=f"{LABELS[name]} (기울기 {k:.2f})")
        per = [b * 1000 / V for b, V in zip(med, Vs)]
        axes[1].plot(Vs, per, marker=MARK[name], ms=4, color=COLORS[name], label=LABELS[name])
    ref = [1e-3 * V for V in (256, 262144)]
    axes[0].plot((256, 262144), [r * 0.4 for r in ref], "k--", lw=0.8, label="기울기 1 참고선")
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xlabel("칸 수 V = n²")
    axes[0].set_yscale("log")
    axes[0].set_ylabel("생성 시간 (ms, 중앙값 · IQR)")
    axes[0].set_title("생성 시간 (log-log)")
    axes[1].set_ylabel("칸 하나당 시간 (µs)")
    axes[1].set_ylim(bottom=0)
    axes[1].set_title("칸당 시간 = 상수 계수")
    axes[0].legend(fontsize=8)
    axes[1].legend(fontsize=8)
    save(fig, "time.png")


def fig_memory(summary):
    rows = load("main_mem_quality.csv")
    g = group(rows, ("method", "V"), "peak_kb")
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for name in ORDER:
        Vs = sorted({int(V) for (mm, V) in g if mm == name})
        med = [st.median(g[(name, str(V))]) for V in Vs]
        summary[name]["mem_slope"] = slope(Vs[2:], med[2:])
        summary[name]["kb_max_V"] = med[-1]
        axes[0].plot(Vs, med, marker=MARK[name], ms=4, color=COLORS[name], label=LABELS[name])
        axes[1].plot(Vs, [m * 1024 / V for m, V in zip(med, Vs)], marker="o", ms=4,
                     color=COLORS[name], label=LABELS[name])
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xlabel("칸 수 V = n²")
        ax.legend(fontsize=8)
    axes[0].set_yscale("log")
    axes[0].set_ylabel("tracemalloc peak (KB)")
    axes[0].set_title("추가 메모리 최대치")
    axes[1].set_ylabel("칸 하나당 바이트")
    axes[1].set_ylim(bottom=0)
    axes[1].set_title("칸당 메모리")
    save(fig, "memory.png")


def fig_quality(summary):
    rows = load("main_mem_quality.csv")
    gd = group(rows, ("method", "n"), "dead_end_ratio")
    gp = group(rows, ("method", "n"), "path_ratio")
    gl = group(rows, ("method", "n"), "path_len")
    ns = sorted({int(r["n"]) for r in rows})
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    # (a) 막다른 길 비율: n=64 상자그림
    nbox = "64" if any(k[1] == "64" for k in gd) else str(ns[-1])
    big = str(ns[-1])
    data = [gd[(m, nbox)] for m in ORDER]
    bp = axes[0].boxplot(data, patch_artist=True, widths=0.5)
    for patch, m in zip(bp["boxes"], ORDER):
        patch.set_facecolor(COLORS[m])
        patch.set_alpha(0.6)
    axes[0].set_xticks([1, 2, 3], [LABELS[m] for m in ORDER])
    axes[0].set_ylabel("막다른 길 / V")
    axes[0].set_title(f"막다른 길 비율 (n={nbox}, {len(data[0])}회)")
    for name in ORDER:
        summary[name]["dead_end"] = st.median(gd[(name, big)])
        summary[name]["path_ratio_max_n"] = st.median(gp[(name, big)])
        lo, med, hi = zip(*[q3(gl[(name, str(n))]) for n in ns])
        axes[1].errorbar(ns, med, yerr=[[b - a for a, b in zip(lo, med)], [c - b for b, c in zip(med, hi)]],
                         marker=MARK[name], ms=4, capsize=3, color=COLORS[name], label=LABELS[name])
        axes[2].plot(ns, [st.median(gp[(name, str(n))]) for n in ns], marker="o", ms=4,
                     color=COLORS[name], label=LABELS[name])
        summary[name]["path_slope"] = slope(ns[2:], med[2:])
    axes[1].set_xscale("log", base=2)
    axes[1].set_yscale("log")
    axes[1].set_xlabel("n")
    axes[1].set_ylabel("해 경로 길이 (칸)")
    axes[1].set_title("해 경로 길이")
    axes[2].set_xscale("log", base=2)
    axes[2].set_yscale("log")
    axes[2].set_xlabel("n")
    axes[2].set_ylabel("해 경로 / V")
    axes[2].set_title("미로 전체 중 해 경로 비율")
    axes[1].legend(fontsize=8)
    save(fig, "quality.png")


def fig_counters(summary):
    rows = load("main_mem_quality.csv")
    ns = sorted({int(r["n"]) for r in rows})
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for name in ORDER:
        g = group(rows, ("method", "n"), "rand_calls")
        axes[0].plot(ns, [st.median(g[(name, str(n))]) / n / n for n in ns], marker="o", ms=4,
                     color=COLORS[name], label=LABELS[name])
    gf = group([r for r in rows if r["method"] == "kruskal"], ("n",), "find_calls")
    axes[0].plot(ns, [st.median(gf[(str(n),)]) / n / n for n in ns], marker="s", ms=4, ls="--",
                 color=COLORS["kruskal"], label="크루스칼 find 호출")
    summary["kruskal"]["find_per_V"] = st.median(gf[(str(ns[-1]),)]) / ns[-1] ** 2
    axes[0].set_xscale("log", base=2)
    axes[0].set_xlabel("n")
    axes[0].set_ylabel("횟수 / V")
    axes[0].set_title("무작위 선택 · find 호출 (칸당)")
    axes[0].legend(fontsize=7)
    gs = group([r for r in rows if r["method"] == "backtrack"], ("n",), "max_stack")
    ys = [st.median(gs[(str(n),)]) / n / n * 100 for n in ns]
    summary["backtrack"]["max_stack_pct_max_n"] = ys[-1]
    axes[1].plot(ns, ys, marker="o", color=COLORS["backtrack"])
    axes[1].set_xscale("log", base=2)
    axes[1].set_ylim(0, 100)
    axes[1].set_xlabel("n")
    axes[1].set_ylabel("최대 스택 깊이 / V (%)")
    axes[1].set_title("백트래킹 스택 최대 깊이")
    gfr = group([r for r in rows if r["method"] == "prim"], ("n",), "max_frontier")
    ys = [st.median(gfr[(str(n),)]) for n in ns]
    summary["prim"]["frontier_slope"] = slope(ns[2:], ys[2:])
    summary["prim"]["max_frontier_max_n"] = ys[-1]
    axes[2].plot(ns, ys, marker="o", color=COLORS["prim"], label="측정")
    axes[2].plot(ns, [ys[-1] * n / ns[-1] for n in ns], "k--", lw=0.8, label="∝ n (= √V)")
    axes[2].set_xscale("log", base=2)
    axes[2].set_yscale("log")
    axes[2].set_xlabel("n")
    axes[2].set_ylabel("후보 목록 최대 길이")
    axes[2].set_title("프림 후보 목록 크기")
    axes[2].legend(fontsize=8)
    save(fig, "counters.png")


def fig_prim_pop(summary):
    rows = load("prim_pop.csv")
    g = group(rows, ("pop", "V"), "ms")
    Vs = sorted({int(r["V"]) for r in rows})
    fig, ax = plt.subplots(figsize=(5.5, 3.8))
    for mode, lab, col in (("swap", "swap 후 pop()", COLORS["prim"]), ("index", "list.pop(k)", "#8A5AB8")):
        med = [st.median(g[(mode, str(V))]) for V in Vs]
        summary["prim"][f"pop_{mode}_slope"] = slope(Vs[2:], med[2:])
        summary["prim"][f"pop_{mode}_ms_max_n"] = med[-1]
        ax.plot(Vs, med, marker="o" if mode == "swap" else "s", ms=4, color=col, label=lab)
    ax.set_xscale("log", base=2)
    ax.set_yscale("log")
    ax.set_xlabel("칸 수 V")
    ax.set_ylabel("생성 시간 (ms, 중앙값)")
    ax.set_title("프림: pop 방식 비교")
    ax.legend(fontsize=8)
    save(fig, "prim_pop.png")


def fig_rect(summary):
    rows = load("rect.csv")
    sq = load("main_mem_quality.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.8))
    Vs = sorted({int(r["V"]) for r in rows})
    for name in ORDER:
        g = group([r for r in rows if r["method"] == name], ("V",), "dead_end_ratio")
        gs = group([r for r in sq if r["method"] == name], ("V",), "dead_end_ratio")
        sv = sorted(int(v[0]) for v in gs)
        axes[0].plot(Vs, [st.median(g[(str(V),)]) for V in Vs], marker=MARK[name], color=COLORS[name],
                     label=f"{LABELS[name]} n×4n")
        axes[0].plot(sv, [st.median(gs[(str(V),)]) for V in sv], ls=":", color=COLORS[name])
        gp = group([r for r in rows if r["method"] == name], ("V",), "path_len")
        gq = group([r for r in sq if r["method"] == name], ("V",), "path_len")
        axes[1].plot(Vs, [st.median(gp[(str(V),)]) for V in Vs], marker=MARK[name], color=COLORS[name],
                     label=f"{LABELS[name]} n×4n")
        axes[1].plot(sv, [st.median(gq[(str(V),)]) for V in sv], ls=":", color=COLORS[name])
        summary[name]["rect_dead_end"] = st.median(g[(str(Vs[-1]),)])
    for ax in axes:
        ax.set_xscale("log", base=2)
        ax.set_xlabel("칸 수 V (점선 = 정사각 격자)")
        ax.legend(fontsize=7)
    axes[0].set_ylabel("막다른 길 / V")
    axes[0].set_title("직사각 격자: 막다른 길 비율")
    axes[1].set_yscale("log")
    axes[1].set_ylabel("해 경로 길이 (칸)")
    axes[1].set_title("직사각 격자: 해 경로 길이")
    save(fig, "rect.png")


def fig_kruskal(summary):
    path = os.path.join(RAW, "kruskal_breakdown.csv")
    if not os.path.exists(path):
        return
    rows = load("kruskal_breakdown.csv")
    ns = sorted({int(r["n"]) for r in rows})
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    styles = [("uf_ms", "shuffled", "유니온-파인드 (무작위 순서)", COLORS["kruskal"], "-", "o"),
              ("uf_ms", "sorted", "유니온-파인드 (순차 순서, 대조군)", COLORS["kruskal"], "--", "s"),
              ("shuffle_ms", "shuffled", "벽 섞기 (shuffle)", "#666666", "-", "^"),
              ("build_ms", "shuffled", "벽 목록 만들기", "#AAAAAA", "-", "v")]
    for key, order, lab, col, ls, mk in styles:
        g = group([r for r in rows if r["order"] == order], ("n",), key)
        ys = [st.median(g[(str(n),)]) * 1000 / n / n for n in ns]
        summary["kruskal"][f"{key}_{order}_us_min_n"] = ys[0]
        summary["kruskal"][f"{key}_{order}_us_max_n"] = ys[-1]
        ax.plot([n * n for n in ns], ys, marker=mk, ms=4, ls=ls, color=col, label=lab)
    ax.set_xscale("log", base=2)
    ax.set_ylim(bottom=0)
    ax.set_xlabel("칸 수 V")
    ax.set_ylabel("칸 하나당 시간 (µs, 중앙값)")
    ax.set_title("크루스칼 단계별 시간: 접근 순서의 영향")
    ax.legend(fontsize=8)
    save(fig, "kruskal_breakdown.png")


def main():
    os.makedirs(FIG, exist_ok=True)
    setup_font()
    summary = {}
    fig_mazes()
    fig_time(summary)
    fig_memory(summary)
    fig_quality(summary)
    fig_counters(summary)
    fig_prim_pop(summary)
    fig_rect(summary)
    fig_kruskal(summary)
    keys = sorted({k for d in summary.values() for k in d})
    with open(os.path.join(ROOT, "results", "summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric"] + ORDER)
        for k in keys:
            w.writerow([k] + [("%.6g" % summary[m][k]) if k in summary[m] else "" for m in ORDER])
    print("  -> summary.csv")
    print_table()


def print_table():
    """캡처용: 가장 큰 크기에서의 결과를 표로 출력."""
    mem = load("main_mem_quality.csv")
    tim = load("main_time.csv")
    n = max(int(r["n"]) for r in tim)
    print()
    print(f"결과 요약 (n = {n}, V = {n * n:,}, seed {len({r['seed'] for r in tim})}개 중앙값)")
    head = "방식" + " " * 10 + "  시간(ms)  메모리(KB)  막다른길  해경로(칸)"
    print(head)
    print("-" * 60)
    for m in ORDER:
        t = st.median(float(r["ms"]) for r in tim if r["method"] == m and int(r["n"]) == n)
        rows = [r for r in mem if r["method"] == m and int(r["n"]) == n]
        kb = st.median(float(r["peak_kb"]) for r in rows)
        de = st.median(float(r["dead_end_ratio"]) for r in rows)
        pl = st.median(int(r["path_len"]) for r in rows)
        name = LABELS[m]
        width = sum(2 if ord(ch) > 0x1100 else 1 for ch in name)  # 한글은 2칸
        print(f"{name}{' ' * (14 - width)}{t:>10.1f}{kb:>12,.0f}{de:>10.1%}{pl:>11,.0f}")
    print("시간·메모리는 컴퓨터마다 다르고, 막다른 길·해 경로는 seed가 같으면 어디서나 같다.")


if __name__ == "__main__":
    main()
