"""방식 3: 랜덤 크루스칼 (유니온-파인드: 경로 압축 + 랭크 합치기)."""
import random

from .grid import Maze


def generate(W, H, seed):
    rng = random.Random(seed)
    m = Maze(W, H)
    right, down = m.right, m.down
    V = W * H
    walls = []
    for i in range(V):
        c = i % W
        if c + 1 < W:
            walls.append(2 * i)
        if i + W < V:
            walls.append(2 * i + 1)
    rng.shuffle(walls)  # 내부적으로 len(walls)-1 번의 무작위 선택

    parent = list(range(V))
    rank = bytearray(V)
    find_calls = 0
    removed = 0
    examined = 0

    def find(x):
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:  # 경로 압축
            parent[x], x = root, parent[x]
        return root

    for w in walls:
        examined += 1
        a, d = w >> 1, w & 1
        b = a + 1 if d == 0 else a + W
        ra = find(a)
        rb = find(b)
        find_calls += 2
        if ra == rb:
            continue  # 같은 집합: 허물면 사이클
        if rank[ra] < rank[rb]:
            ra, rb = rb, ra
        parent[rb] = ra
        if rank[ra] == rank[rb]:
            rank[ra] += 1
        if d == 0:
            right[a] = 1
        else:
            down[a] = 1
        removed += 1
        if removed == V - 1:
            break
    m.stats = {
        "rand_calls": max(len(walls) - 1, 0),
        "find_calls": find_calls,
        "walls_examined": examined,
        "walls_total": len(walls),
    }
    return m
