"""전체 실험 실행. 결과는 results/raw/*.csv 로 저장한다.

python -m bench.run            # 전체 (중간 제출 설계 그대로: n=16..512, seed 0..29)
python -m bench.run --quick    # 빠른 확인용 (n=16..64, seed 0..4)
"""
import argparse
import ast
import csv
import gc
import inspect
import io
import os
import platform
import sys
import time
import tracemalloc
import tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from check import is_perfect, quality  # noqa: E402
from src import backtrack, prim  # noqa: E402
from src.methods import METHODS  # noqa: E402

RAW = os.path.join(ROOT, "results", "raw")


def timed(gen, W, H, seed, **kw):
    gc.collect()
    t0 = time.perf_counter_ns()
    m = gen(W, H, seed, **kw)
    t1 = time.perf_counter_ns()
    return m, (t1 - t0) / 1e6  # ms


def peak_kb(gen, W, H, seed, **kw):
    gc.collect()
    tracemalloc.start()
    tracemalloc.reset_peak()
    m = gen(W, H, seed, **kw)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return m, peak / 1024


def write(name, rows):
    path = os.path.join(RAW, name)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"  -> {os.path.relpath(path, ROOT)} ({len(rows)} rows)")


def main_experiment(sizes, seeds):
    """실험 1: 정사각 격자, 세 방식, 시간 / 메모리 / 품질 / 계수기."""
    time_rows, mem_rows = [], []
    for n in sizes:
        for name, gen in METHODS.items():
            timed(gen, n, n, seeds[0])  # 워밍업 1회 (버림)
            for s in seeds:
                m, ms = timed(gen, n, n, s)
                time_rows.append({"method": name, "n": n, "V": n * n, "seed": s, "ms": ms})
            for s in seeds:
                m, kb = peak_kb(gen, n, n, s)
                assert is_perfect(m), (name, n, s)
                q = quality(m)
                row = {"method": name, "n": n, "V": n * n, "seed": s, "peak_kb": kb}
                row.update(q)
                for k in ("rand_calls", "find_calls", "max_stack", "max_frontier"):
                    row[k] = m.stats.get(k, "")
                mem_rows.append(row)
            print(f"  n={n:4d} {name:9s} done", flush=True)
    write("main_time.csv", time_rows)
    write("main_mem_quality.csv", mem_rows)


def prim_pop_experiment(sizes, seeds):
    """실험 2: 프림 pop 방식 (swap-pop vs list.pop(k))."""
    rows = []
    for n in sizes:
        for mode in ("swap", "index"):
            timed(prim.generate, n, n, seeds[0], pop=mode)
            for s in seeds:
                m, ms = timed(prim.generate, n, n, s, pop=mode)
                rows.append({"pop": mode, "n": n, "V": n * n, "seed": s, "ms": ms,
                             "max_frontier": m.stats["max_frontier"]})
        print(f"  prim pop n={n} done", flush=True)
    write("prim_pop.csv", rows)


def rect_experiment(sizes, seeds):
    """실험 3: 직사각 격자 n x 4n (W=4n, H=n)."""
    rows = []
    for n in sizes:
        W, H = 4 * n, n
        for name, gen in METHODS.items():
            timed(gen, W, H, seeds[0])
            for s in seeds:
                m, ms = timed(gen, W, H, s)
                assert is_perfect(m)
                q = quality(m)
                rows.append({"method": name, "W": W, "H": H, "V": W * H, "seed": s, "ms": ms, **q})
        print(f"  rect {H}x{W} done", flush=True)
    write("rect.csv", rows)


def recursion_experiment(sizes):
    """실험 4: 재귀 버전 백트래킹이 기본 재귀 한도에서 어디까지 되는가."""
    rows = []
    limit = sys.getrecursionlimit()
    for n in sizes:
        ok = 0
        for s in range(10):
            try:
                backtrack.generate_recursive(n, n, s)
                ok += 1
            except RecursionError:
                pass
        mx = max(backtrack.generate(n, n, s).stats["max_stack"] for s in range(10))
        rows.append({"n": n, "V": n * n, "recursion_limit": limit,
                     "success_of_10": ok, "max_stack_iterative": mx})
    write("recursion.csv", rows)


def kruskal_breakdown(sizes, seeds):
    """실험 6: 크루스칼 시간을 단계별로 나누고, 벽을 섞지 않은 대조군과 비교.

    src/kruskal.py 와 같은 코드를 단계 사이에 시계를 넣어 다시 쓴 것.
    order='shuffled' : 원래 방식 (무작위 순서 -> 메모리를 여기저기 접근)
    order='sorted'   : 섞은 뒤 다시 wall id 순으로 정렬 (같은 작업량, 순차 접근)
                       -> 미로로서는 의미 없음. 접근 순서의 영향만 보려는 대조군.
    """
    import random
    rows = []
    for n in sizes:
        W = H = n
        V = W * H
        for order in ("shuffled", "sorted"):
            for s in [seeds[0]] + list(seeds):
                gc.collect()
                t0 = time.perf_counter_ns()
                rng = random.Random(s)
                walls = []
                for i in range(V):
                    if i % W + 1 < W:
                        walls.append(2 * i)
                    if i + W < V:
                        walls.append(2 * i + 1)
                t1 = time.perf_counter_ns()
                rng.shuffle(walls)
                t2 = time.perf_counter_ns()
                if order == "sorted":
                    walls.sort()
                t3 = time.perf_counter_ns()
                parent = list(range(V))
                rank = bytearray(V)
                removed = 0
                for w in walls:
                    a, d = w >> 1, w & 1
                    b = a + 1 if d == 0 else a + W
                    ra = a
                    while parent[ra] != ra:
                        ra = parent[ra]
                    while parent[a] != ra:
                        parent[a], a = ra, parent[a]
                    rb = b
                    while parent[rb] != rb:
                        rb = parent[rb]
                    while parent[b] != rb:
                        parent[b], b = rb, parent[b]
                    if ra == rb:
                        continue
                    if rank[ra] < rank[rb]:
                        ra, rb = rb, ra
                    parent[rb] = ra
                    if rank[ra] == rank[rb]:
                        rank[ra] += 1
                    removed += 1
                    if removed == V - 1:
                        break
                t4 = time.perf_counter_ns()
                rows.append({"order": order, "n": n, "V": V, "seed": s,
                             "build_ms": (t1 - t0) / 1e6, "shuffle_ms": (t2 - t1) / 1e6,
                             "uf_ms": (t4 - t3) / 1e6})
            rows.pop(-len(seeds) - 1)  # 워밍업 1회 버림
        print(f"  kruskal breakdown n={n} done", flush=True)
    write("kruskal_breakdown.csv", rows)


def code_lines():
    """실험 5: 핵심 생성 함수 줄 수 (주석, 빈 줄, docstring 제외)."""
    rows = []
    for name, fn in METHODS.items():
        src = inspect.getsource(fn)
        tree = ast.parse(src)
        doc_lines = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant):
                    doc_lines.update(range(first.lineno, first.end_lineno + 1))
        code = set()
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type in (tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE,
                            tokenize.INDENT, tokenize.DEDENT, tokenize.ENDMARKER):
                continue
            for ln in range(tok.start[0], tok.end[0] + 1):
                if ln not in doc_lines:
                    code.add(ln)
        rows.append({"method": name, "lines": len(code)})
    write("code_lines.csv", rows)


def env_info():
    info = {
        "python": sys.version.split()[0],
        "implementation": platform.python_implementation(),
        "os": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor() or "",
        "cpu_count": os.cpu_count(),
    }
    try:
        with open("/proc/cpuinfo") as f:
            for line in f:
                if line.startswith("model name"):
                    info["cpu"] = line.split(":", 1)[1].strip()
                    break
        with open("/proc/meminfo") as f:
            info["mem_total"] = f.readline().split(":", 1)[1].strip()
    except OSError:
        pass
    with open(os.path.join(RAW, "env.txt"), "w") as f:
        for k, v in info.items():
            f.write(f"{k}: {v}\n")
    print("  env:", info)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--only", type=int, help="실험 번호 하나만 실행 (1~6)")
    a = ap.parse_args()
    os.makedirs(RAW, exist_ok=True)
    if a.quick:
        sizes, seeds = [16, 32, 64], list(range(5))
        rect_sizes, rec_sizes = [8, 16], [16, 32]
    else:
        sizes, seeds = [16, 32, 64, 128, 256, 512], list(range(30))
        rect_sizes, rec_sizes = [16, 32, 64, 128], [16, 24, 32, 48, 64]
    t0 = time.time()
    env_info()
    jobs = {
        1: ("main", lambda: main_experiment(sizes, seeds)),
        2: ("prim pop", lambda: prim_pop_experiment(sizes, seeds)),
        3: ("rect", lambda: rect_experiment(rect_sizes, seeds)),
        4: ("recursion", lambda: recursion_experiment(rec_sizes)),
        5: ("code lines", code_lines),
        6: ("kruskal breakdown", lambda: kruskal_breakdown(sizes, seeds[:10])),
    }
    for k, (label, fn) in jobs.items():
        if a.only and k != a.only:
            continue
        print(f"[{k}] {label}")
        fn()
    print(f"total {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
