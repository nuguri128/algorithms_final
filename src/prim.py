"""방식 2: 랜덤 프림.

후보 목록에는 '미로 안 칸'과 '미로 밖 칸' 사이의 벽(wall id = 2*i + d)을 넣는다.
pop 방식 두 가지:
  swap  : 뽑은 자리에 마지막 원소를 옮기고 pop()  -> 한 번에 O(1)
  index : list.pop(k)                            -> 뒤 원소를 당기므로 O(후보 수)
"""
import random

from .grid import Maze


def generate(W, H, seed, pop="swap"):
    rng = random.Random(seed)
    m = Maze(W, H)
    right, down = m.right, m.down
    V = W * H
    inside = bytearray(V)
    frontier = []
    rand_calls = 0
    max_frontier = 0

    def add_walls(i):
        r, c = divmod(i, W)
        if c + 1 < W and not inside[i + 1]:
            frontier.append(2 * i)
        if r + 1 < H and not inside[i + W]:
            frontier.append(2 * i + 1)
        if c > 0 and not inside[i - 1]:
            frontier.append(2 * (i - 1))
        if r > 0 and not inside[i - W]:
            frontier.append(2 * (i - W) + 1)

    inside[0] = 1
    add_walls(0)
    swap = pop == "swap"
    while frontier:
        n = len(frontier)
        if n > max_frontier:
            max_frontier = n
        k = rng.randrange(n)
        rand_calls += 1
        if swap:
            w = frontier[k]
            frontier[k] = frontier[-1]
            frontier.pop()
        else:
            w = frontier.pop(k)
        a, d = w >> 1, w & 1
        b = a + 1 if d == 0 else a + W
        if inside[a] and inside[b]:
            continue  # 두 칸 모두 이미 미로 안: 허물면 사이클
        new = b if inside[a] else a
        if d == 0:
            right[a] = 1
        else:
            down[a] = 1
        inside[new] = 1
        add_walls(new)
    m.stats = {"rand_calls": rand_calls, "max_frontier": max_frontier}
    return m
