"""미로를 PNG 로 그리기 (측정과 무관, 보고서 그림용). Pillow 필요."""
from collections import deque

from PIL import Image, ImageDraw


def solution_path(m):
    prev = [-1] * m.V
    prev[0] = 0
    q = deque([0])
    while q:
        i = q.popleft()
        for j in m.neighbors(i):
            if prev[j] < 0:
                prev[j] = i
                q.append(j)
    path, i = [], m.V - 1
    while i != 0:
        path.append(i)
        i = prev[i]
    path.append(0)
    return path[::-1]


def render(m, path_file, cell=14, wall=2, show_path=True,
           bg=(255, 255, 255), fg=(30, 30, 40), hl=(240, 130, 40)):
    W, H = m.W, m.H
    img = Image.new("RGB", (W * cell + wall, H * cell + wall), bg)
    d = ImageDraw.Draw(img)
    if show_path and m.V > 1:
        p = solution_path(m)
        pts = [((i % W) * cell + cell / 2 + wall / 2, (i // W) * cell + cell / 2 + wall / 2) for i in p]
        d.line(pts, fill=hl, width=max(2, cell // 3), joint="curve")
    # 바깥 테두리 (입구: 왼쪽 위, 출구: 오른쪽 아래)
    d.rectangle([0, 0, W * cell + wall - 1, wall - 1], fill=fg)
    d.rectangle([0, H * cell, W * cell + wall - 1, H * cell + wall - 1], fill=fg)
    d.rectangle([0, cell + wall, wall - 1, H * cell + wall - 1], fill=fg)
    d.rectangle([W * cell, 0, W * cell + wall - 1, (H - 1) * cell], fill=fg)
    for i in range(m.V):
        r, c = divmod(i, W)
        x, y = c * cell, r * cell
        if c + 1 < W and not m.right[i]:
            d.rectangle([x + cell, y, x + cell + wall - 1, y + cell + wall - 1], fill=fg)
        if r + 1 < H and not m.down[i]:
            d.rectangle([x, y + cell, x + cell + wall - 1, y + cell + wall - 1], fill=fg)
    img.save(path_file)
    return img
