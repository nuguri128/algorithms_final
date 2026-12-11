from . import backtrack, kruskal, prim

METHODS = {
    "backtrack": backtrack.generate,
    "prim": prim.generate,
    "kruskal": kruskal.generate,
}

LABELS = {
    "backtrack": "재귀 백트래킹",
    "prim": "랜덤 프림",
    "kruskal": "랜덤 크루스칼",
}
