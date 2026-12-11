"""완전 미로 검사와 품질 지표.

python check.py            # 세 방식 x 여러 크기/시드 정확성 검사
"""
from collections import deque
import sys

from src.methods import METHODS


def bfs(m, start=0):
    dist = [-1] * m.V
    dist[start] = 0
    q = deque([start])
    while q:
        i = q.popleft()
        for j in m.neighbors(i):
            if dist[j] < 0:
                dist[j] = dist[i] + 1
                q.append(j)
    return dist


def is_perfect(m):
    """허문 벽 = V-1 이고 모든 칸에 닿으면 신장 트리 = 완전 미로."""
    if m.opened() != m.V - 1:
        return False
    return min(bfs(m)) >= 0


def quality(m):
    """막다른 길 비율, 해 경로 길이(왼쪽 위 -> 오른쪽 아래, 칸 수)."""
    dead = sum(1 for i in range(m.V) if len(m.neighbors(i)) == 1)
    dist = bfs(m, 0)
    path_cells = dist[m.V - 1] + 1
    return {
        "dead_end_ratio": dead / m.V,
        "path_len": path_cells,
        "path_ratio": path_cells / m.V,
    }


def main():
    ok = True
    for name, gen in METHODS.items():
        for W, H in [(1, 1), (1, 7), (5, 5), (16, 16), (64, 64), (32, 128)]:
            for seed in range(5):
                m = gen(W, H, seed)
                good = is_perfect(m)
                ok &= good
                if not good:
                    print(f"FAIL {name} {W}x{H} seed={seed}")
        # 같은 시드 -> 같은 미로 (재현성)
        a, b = gen(20, 20, 3), gen(20, 20, 3)
        if a.right != b.right or a.down != b.down:
            ok = False
            print(f"FAIL {name}: 같은 seed 인데 미로가 다름")
    print("ALL OK" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
