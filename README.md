# 미로 생성 알고리즘 비교 (algorithms_final)

고급알고리즘 개인프로젝트 (2026). n × n 격자에서 **완전 미로(= 격자 그래프의 신장 트리)** 를 만드는 세 방식을 같은 조건에서 비교한다.

| 방식 | 파일 | 핵심 아이디어 |
|---|---|---|
| 재귀 백트래킹 (무작위 DFS) | `src/backtrack.py` | 안 가 본 이웃으로 무작위 이동, 막히면 스택으로 되돌아감 |
| 랜덤 프림 | `src/prim.py` | 미로 경계의 벽 후보 중 하나를 무작위로 골라 확장 |
| 랜덤 크루스칼 | `src/kruskal.py` | 모든 벽을 섞고 유니온-파인드로 사이클이 안 생기는 벽만 허묾 |

비교 기준: 생성 시간, 추가 메모리 최대치, 미로 품질(막다른 길 비율 · 해 경로 길이), 구현 난이도(핵심 코드 줄 수).

## 실행 방법

필요한 것: Python 3.10 이상. 생성 코드와 측정은 표준 라이브러리만 쓰고, 그래프·그림에만 `matplotlib`, `Pillow` 가 필요하다.

```bash
git clone https://github.com/nuguri128/algorithms_final.git
cd algorithms_final
python -m pip install -r requirements.txt

python check.py              # 1) 정확성 검사 -> "ALL OK"
python -m bench.run --quick  # 2) 빠른 확인 (몇 초)
python -m bench.run          # 3) 전체 실험 (보고서와 같은 설정, 약 10~15분)
python -m bench.plot         # 4) 그래프 + 요약표 생성
```

Windows에서 `python` 대신 `py` 를 써야 할 수 있다. 명령은 모두 저장소 최상위 폴더에서 실행한다. GitHub의 Code > Download ZIP으로 받았다면 압축을 푼 `algorithms_final-main` 폴더 안에서 실행한다.

## 결과 파일

```
results/
├─ raw/
│  ├─ main_time.csv          실험 1: 생성 시간 (방식 × n × seed)
│  ├─ main_mem_quality.csv   실험 1: 메모리 peak, 품질 지표, 계수기
│  ├─ prim_pop.csv           실험 2: 프림 swap-pop vs list.pop(k)
│  ├─ rect.csv               실험 3: 직사각 격자 n × 4n
│  ├─ recursion.csv          실험 4: 재귀 버전 백트래킹과 재귀 한도
│  ├─ code_lines.csv         실험 5: 생성 함수 줄 수
│  └─ env.txt                측정 환경
├─ fig/                      그래프와 미로 그림 (bench.plot 이 생성)
└─ summary.csv               보고서에 인용한 요약 수치
```

`results/` 에 들어 있는 값은 보고서에 쓴 측정값이다. 다시 돌리면 덮어쓴다. 시간과 메모리는 기계마다 다르지만, 품질 지표와 계수기는 seed가 같으면 어디서 돌려도 똑같이 나온다.

## 실험 설정

| 항목 | 값 |
|---|---|
| 격자 크기 n | 16, 32, 64, 128, 256, 512 (V = 256 ~ 262,144) |
| 반복 | 크기 · 방식마다 워밍업 1회(버림) + seed 0~29 (30회), 중앙값과 사분위 범위 보고 |
| 입력 | 격자 크기와 seed 뿐. 세 방식에 같은 seed 목록 (`random.Random(seed)`) |
| 시간 | `time.perf_counter_ns`, 생성 함수만. 매 실행 전 `gc.collect()` |
| 메모리 | `tracemalloc` peak, 시간 측정과 별도 실행 |
| 정확성 | 모든 메모리 실행 결과에 대해 허문 벽 = V−1, BFS로 모든 칸 도달 확인 |

입력 데이터 파일은 따로 없다. 미로는 (방식, 크기, seed)로 완전히 다시 만들어진다.

## 저장소 구성

```
src/        backtrack.py  prim.py  kruskal.py  grid.py(공통 표현)  draw.py(그림)  methods.py
check.py    완전 미로 검사, 품질 지표
bench/      run.py(측정)  plot.py(그래프)
results/    측정 결과
report/     보고서 (report.pdf, 원본 report.html)
```

## 출처

- 알고리즘 설명: Wikipedia "Maze generation algorithm", 수업 자료(그래프 탐색, 최소 신장 트리, 유니온-파인드의 경로 압축 + 랭크 합치기).
- Python 문서: `random`, `time.perf_counter_ns`, `tracemalloc`, `tokenize`.
- 코드는 위 설명을 바탕으로 새로 작성했으며 외부 코드를 복사하지 않았다. AI 사용 내역은 보고서 마지막 장에 적었다.
- 라이브러리: 생성·측정은 Python 표준 라이브러리(`random`, `time`, `tracemalloc`, `collections`)만 사용. 그래프는 `matplotlib`, 미로 그림은 `Pillow`.
