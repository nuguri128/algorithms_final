"""방식 1: 재귀 백트래킹 (무작위 DFS), 명시적 스택 버전.

파이썬 기본 재귀 한도(1000)에 걸리지 않도록 재귀 대신 list 를 스택으로 쓴다.
재귀 버전(generate_recursive)은 한도 문제를 보여 주는 추가 실험용이다.
"""
import random

from .grid import Maze


def generate(W, H, seed):
    rng = random.Random(seed)
    m = Maze(W, H)
    right, down = m.right, m.down
    V = W * H
    visited = bytearray(V)
    visited[0] = 1
    stack = [0]
    max_depth = 1
    rand_calls = 0
    while stack:
        i = stack[-1]
        r, c = divmod(i, W)
        cand = []
        if c + 1 < W and not visited[i + 1]:
            cand.append(i + 1)
        if r + 1 < H and not visited[i + W]:
            cand.append(i + W)
        if c > 0 and not visited[i - 1]:
            cand.append(i - 1)
        if r > 0 and not visited[i - W]:
            cand.append(i - W)
        if not cand:
            stack.pop()
            continue
        j = cand[rng.randrange(len(cand))]
        rand_calls += 1
        if j == i + 1:
            right[i] = 1
        elif j == i - 1:
            right[j] = 1
        elif j == i + W:
            down[i] = 1
        else:
            down[j] = 1
        visited[j] = 1
        stack.append(j)
        if len(stack) > max_depth:
            max_depth = len(stack)
    m.stats = {"rand_calls": rand_calls, "max_stack": max_depth}
    return m


def generate_recursive(W, H, seed):
    """같은 알고리즘을 재귀로 짠 버전 (추가 실험: 재귀 한도 확인용)."""
    rng = random.Random(seed)
    m = Maze(W, H)
    visited = bytearray(W * H)

    def visit(i):
        visited[i] = 1
        while True:
            r, c = divmod(i, W)
            cand = []
            if c + 1 < W and not visited[i + 1]:
                cand.append(i + 1)
            if r + 1 < H and not visited[i + W]:
                cand.append(i + W)
            if c > 0 and not visited[i - 1]:
                cand.append(i - 1)
            if r > 0 and not visited[i - W]:
                cand.append(i - W)
            if not cand:
                return
            j = cand[rng.randrange(len(cand))]
            if j == i + 1:
                m.right[i] = 1
            elif j == i - 1:
                m.right[j] = 1
            elif j == i + W:
                m.down[i] = 1
            else:
                m.down[j] = 1
            visit(j)

    visit(0)
    return m
