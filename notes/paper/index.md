# 논문 작업

논문 원고를 준비하면서 정한 것과 진행 상태를 적어 두는 곳입니다. 원본은 `notes/paper/*.md` 이고, 고친 뒤 `build_site.py` 를 다시 돌리면 반영됩니다.

## 기본 정보

| 항목 | 내용 |
|---|---|
| 제목(가안) | |
| 투고 대상 | |
| 목표 일정 | |
| 저자 | |

## 진행 상태

| 부분 | 상태 | 메모 |
|---|---|---|
| Abstract | 시작 전 | |
| Introduction | 시작 전 | |
| Results | 시작 전 | |
| Discussion | 시작 전 | |
| Methods | 시작 전 | |
| Figure | 시작 전 | |
| Supplementary | 시작 전 | |

## 페이지

- [원고 구성](outline.md) — 핵심 주장과 섹션별 개요
- [Figure 계획](figures.md) — figure 별 내용 · 출처 · 상태
- [할 일 · 결정 기록](log.md) — 남은 일과 날짜별 결정
- [scCap 인용 메모](#sccap) — 환자 표현형 예측에 single-cell FM 임베딩을 활용한 사례

## scCap · scGPT 임베딩을 활용한 환자 표현형 예측 { #sccap }

**Introduction 인용 요지** — 사전학습한 single-cell foundation model의 임베딩은 유전자 발현량으로 만든 세포 군집을 다듬는 데 유용할 수 있다. Noh 등은 이 두 정보를 순서대로 결합해 세포 유형을 미리 지정하지 않고도 환자의 질환 상태를 예측했다.

Noh J, Shin Y, Kim M, Oh M. [Annotation-free phenotype prediction using knowledge-augmented clustering from single-cell RNA sequencing data](https://doi.org/10.1093/bib/bbag395). *Briefings in Bioinformatics*. 2026, 27(4), bbag395. [PMID 42476548](https://pubmed.ncbi.nlm.nih.gov/42476548/)

### 임베딩이 기여한 단계

scCap은 먼저 유전자 발현량으로 세포를 묶었다. 이어서 사전학습한 scGPT의 512차원 세포 임베딩 공간에서 이질적인 군집을 나누고 서로 유사한 군집을 합쳤다. 계층적 다중 인스턴스 학습(MIL) 모델은 세포와 군집에 각각 가중치를 부여해 환자별 표현형을 예측했다(Fig. 1, p. 3).

**핵심 근거는 Fig. 2a(p. 7)의 비교 실험이다.** 초기 군집 형성과 군집 조정에 각각 어떤 정보를 쓸지 바꿨을 때, 세 데이터셋 모두에서 **발현량 → scGPT** 조합의 평균 AUROC가 가장 높았다. 두 단계 모두 발현량만 쓰거나 scGPT만 쓰는 경우, 순서를 뒤집은 scGPT → 발현량 조합보다 높았다.

### scCap 전체 모델의 성능

| 데이터셋 | 환자 수 | AUROC | AUPRC |
|---|---:|---:|---:|
| COVID | 50 | 0.93 ± 0.03 | 0.97 ± 0.01 |
| Cardio | 42 | 0.97 ± 0.01 | 0.96 ± 0.01 |
| Kidney | 77 | 0.94 ± 0.02 | 0.91 ± 0.04 |

Tables 1–2(p. 6). 각 데이터셋에서 중첩 교차검증(외부 5겹, 내부 5겹)을 5회 반복한 평균 ± 표준편차다. scCap은 세 데이터셋에서 두 지표 모두 비교 모델 4개보다 높은 평균을 기록했다.

**Discussion에서의 해석** — 발현량과 임베딩을 결합하는 방식에 따라 환자 단위 예측 성능이 달라질 수 있다는 선행 사례로 인용한다. 임베딩을 어느 단계에 쓰면 유용한지는 Fig. 2a로, 전체 모델의 성능은 Table 2로 뒷받침한다. Kidney는 정상·만성 신장질환·급성 신부전을 구분한 연구다. 이식 거부반응, 이식편 생존, 외부 코호트 일반화는 검증하지 않았다.

### 영문 인용 문장 초안

> Across three datasets, Noh et al. (2026) found that refining expression-based cell clusters with pretrained scGPT embeddings improved patient-level phenotype prediction, yielding higher mean AUROC than using either representation alone for both clustering steps.

??? example "BibTeX 복사"

    ```bibtex
    @article{Noh2026scCap,
      author  = {Noh, Janghyun and Shin, Yoobin and Kim, Min and Oh, Minsik},
      title   = {Annotation-free phenotype prediction using knowledge-augmented clustering from single-cell {RNA} sequencing data},
      journal = {Briefings in Bioinformatics},
      year    = {2026},
      volume  = {27},
      number  = {4},
      pages   = {bbag395},
      doi     = {10.1093/bib/bbag395}
    }
    ```
