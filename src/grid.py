"""격자 미로의 공통 표현.

칸 번호: i = r * W + c  (0 <= r < H, 0 <= c < W)
미로는 bytearray 두 개로 저장한다.
  right[i] = 1  ->  칸 i 와 칸 i+1 사이 벽이 허물어짐
  down[i]  = 1  ->  칸 i 와 칸 i+W 사이 벽이 허물어짐
허물 수 있는 벽(간선)은 wall id 로 부른다: w = 2*i + d  (d=0 오른쪽, d=1 아래)
"""


class Maze:
    __slots__ = ("W", "H", "right", "down", "stats")

    def __init__(self, W, H):
        self.W = W
        self.H = H
        self.right = bytearray(W * H)
        self.down = bytearray(W * H)
        self.stats = {}

    @property
    def V(self):
        return self.W * self.H

    def opened(self):
        """허문 벽 개수."""
        return sum(self.right) + sum(self.down)

    def neighbors(self, i):
        """칸 i 에서 벽 없이 갈 수 있는 이웃 칸들."""
        W = self.W
        out = []
        if self.right[i]:
            out.append(i + 1)
        if self.down[i]:
            out.append(i + W)
        if i % W and self.right[i - 1]:
            out.append(i - 1)
        if i >= W and self.down[i - W]:
            out.append(i - W)
        return out
