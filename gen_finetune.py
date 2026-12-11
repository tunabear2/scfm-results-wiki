#!/usr/bin/env python
"""fine-tuning·헤드 작업 8건(2026-07-30 ~ 09-09)의 catalog YAML 생성 + 기존 항목 정리.

사용:  .venv/bin/python gen_tables.py && .venv/bin/python gen_finetune.py
결과 문장은 DW 의 fm/WORKLOG.md · archive/results_by_date/<날짜>_*/README.md 에 적힌 수치 그대로.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent
CAT = ROOT / "catalog"
SRC = Path("/home/tunabear2/DW")
RBD = "archive/results_by_date"
T = "wiki:tables/"

ENTRIES = [
    dict(
        id="2026-07-30-zeroedmm-frozen-survival",
        title="GSE21374 zeroedmm → 6 FM 보존 우선 전처리 + frozen 생존 결과",
        date="2026-07-30", theme="finetune", kind="experiment",
        question="보존 우선 처방으로 바꾼 array 입력에서, frozen 임베딩 + 선형 Cox 헤드만으로 6 FM 이 PCA 기준선을 넘는가",
        results=[
            "처방: 2^x−1 → π̂ → log1p(π̂×L′) (보존 우선). GSE21374 첫 생검 105명 / 사건 30, 환자 단위 5×5 CV",
            "frozen pooled OOF C: scFoundation 0.8603 / scGPT 0.8472 / Geneformer 0.8464 / scBERT 0.8421 / PCA-16 0.8151 / CellFM 0.6957 / scLong 0.6306",
            "셔플 라벨 대조는 7개 모두 0.49~0.50",
            "이후 Cox 헤드·C-index 규약이 바뀌어(09-01 재설계, Uno C 병기) 뒤 실험의 수치와 직접 비교할 수 없다",
        ],
        tags=["fine-tuning", "frozen", "linear Cox", "zeroedmm", "GSE21374", "6 FM"],
        sources=dict(doc="docs/GSE21374_zeroedmm_pipeline.md", report_dir=f"{RBD}/2026-07-30_zeroedmm_preserve_first_frozen",
                     code="scripts/run_zeroedmm.sh", worklog="docs/METHODS_gse21374_zeroedmm.md §9"),
        tables=[dict(path=T + "2026-07-30_frozen_pooled_oof.csv", source="runs/survival/*.json",
                     caption="frozen 임베딩 + 선형 Cox 의 pooled OOF C-index (PCA-16 기준선 포함), C 내림차순.")],
    ),
    dict(
        id="2026-07-31-three-stage-survival-pipeline",
        title="3-Stage 생존 파이프라인 (외부 adapt → GSE21374 Cox → predict)",
        date="2026-07-31", theme="finetune", kind="experiment",
        question="backbone 을 외부 이식 array 코퍼스로 적응시킨 뒤 GSE21374 에서 Cox 헤드를 학습하면 frozen 보다 좋아지는가, 새 코호트 예측까지 성립하는가",
        results=[
            "구성: Stage 1 = GSE36059 + GSE147089 로 continued pretraining(full FT, 데이터셋 균등 interleave) → Stage 2 = GSE21374 Cox 헤드(선형 / 병목 64 어댑터) → Stage 3 = predict",
            "기록 수치(pooled OOF, frozen / self-adapt / stage1): scBERT 0.807/0.820/0.830, Geneformer 0.838/…, PCA16 0.826. full FT 는 scGPT 0.766→0.717, scFoundation 0.808→0.669 로 하락",
            "Breslow 기저위험 시프트 불일치 버그 수정: c-index 는 12개 전부 무변경, IBS 는 전 모델 개선 (scGPT 0.1679→0.1532, scBERT 0.1544→0.1304, scLong 0.1982→0.1608)",
            "GSE36059 410개 중 281개가 GSE21374 재등재(주 코호트 104/105) → 이 Stage 1 은 transductive 라 독립 추정치가 아니다",
            "최종 모델 epoch 은 train c-index 가 아니라 pooled OOF 곡선 + 1-SE 규칙으로 고른다 (train 기준이면 in-sample 0.989 vs OOF 0.787)",
        ],
        tags=["fine-tuning", "full FT", "continued pretraining", "Cox head", "Breslow", "GSE21374", "GSE36059", "6 FM"],
        sources=dict(doc="fm/WORKLOG.md", report_dir=f"{RBD}/2026-07-31_three_stage_survival_pipeline",
                     code="scripts/run_adapted_pipeline.sh", worklog="fm/WORKLOG 2026-07-31 — 3-Stage 생존 파이프라인"),
        tables=[
            dict(path=T + "2026-07-31_three_stage_pooled_oof.csv", source="runs/<model>/prog_*/prognosis.json",
                 caption="모델 × arm 의 pooled OOF C · 시간의존 AUC · IBS. 서버에 남아 있는 prognosis.json 에서 집계한 값이라 위 기록 수치와 일부 다르다."),
            dict(path=T + "2026-07-31_stage1_external_adapt.csv", source="runs/<model>/stage1_external/adapt_report.json",
                 caption="Stage 1 외부 코퍼스 full FT 의 학습 설정과 best epoch. 6개 중 4개가 마지막 epoch 에서 best."),
        ],
    ),
    dict(
        id="2026-08-05-side-adapter-stage1-stage2",
        title="side-adapter Stage 1 실행 + Stage 2 결과 (5개 모델)",
        date="2026-08-05", updated="2026-08-10", theme="finetune", kind="experiment",
        question="백본을 동결하고 side-adapter 만 학습(SC + 외부 array)하면 GSE21374 생존 예측이 frozen 보다 좋아지는가",
        results=[
            "Stage 1 코퍼스: E-MTAB-12051 SC 53,630 세포/16명 + GSE147089 array 224 (GSE36059 제거 → 재등재 누수 없음). 5/6 완료, scLong 은 10시간/epoch 라 중단",
            "5개 모두 백본 이동 텐서 0 (설계 목표 달성). 전부 마지막 epoch 가 best — 수렴 전",
            "드리프트: 기준(cos>0.9 & kNN@10>0.7) 통과는 Geneformer·scBERT 뿐. CellFM(CKA 0.083)·scFoundation(cos 0.190)은 표현 붕괴",
            "pooled OOF C (선형 헤드) frozen → adapter: scGPT 0.772→0.711, Geneformer 0.813→0.839, scBERT 0.820→0.807, CellFM 0.585→0.697, scFoundation 0.821→0.841 — 어느 것도 CI 가 분리되지 않고 PCA-16 기준선(0.826)과도 겹친다",
            "드리프트와 c-index 가 어긋난다: CellFM 은 표현이 무너졌는데 c-index 는 올랐다 (사건 30건에서 CI 폭과 같은 크기)",
        ],
        tags=["fine-tuning", "side-adapter", "continual learning", "drift", "Cox head", "GSE21374", "E-MTAB-12051"],
        sources=dict(doc="fm/WORKLOG.md", report_dir=f"{RBD}/2026-08-05_side_adapter_stage1_stage2",
                     code="scripts/run_stage1_adapter.sh", worklog="fm/WORKLOG 2026-08-05~10 — Stage 1 어댑터 실행 + Stage 2 결과 (5개 모델)"),
        tables=[
            dict(path=T + "2026-08-05_side_adapter_pooled_oof.csv", source="runs/<model>/prog_emb_adapter_{frozen,adapter}_*/prognosis.json",
                 caption="Cox 헤드 3종별 frozen vs side-adapter pooled OOF C (환자 단위 5×5 CV, 95% CI)."),
            dict(path=T + "2026-08-05_side_adapter_drift.csv", source="runs/<model>/emb_adapter/drift_report.json",
                 caption="어댑터를 붙인 임베딩과 frozen 임베딩의 차이 (GSE21374 105 샘플, 같은 프로세스·같은 토큰)."),
            dict(path=T + "2026-08-05_side_adapter_stage1.csv", source="runs/<model>/stage1_adapter/adapt_report.json",
                 caption="Stage 1 side-adapter 학습 요약: 학습 파라미터 비율 0.3~0.5 %, 백본 이동 0."),
        ],
    ),
    dict(
        id="2026-08-18-panpcpm-stage1-adapt",
        title="PANP+CPM 입력으로 side-adapter 재학습 (epoch 3배) + 하류 평가",
        date="2026-08-18", updated="2026-08-26", theme="finetune", kind="experiment",
        question="입력을 PANP+CPM 으로 맞추고 epoch 을 3배로 늘리면 side-adapter 가 frozen 을 이기는가",
        results=[
            "기존 adapt 산출물은 전부 PANP 이전 입력이었고 12개 run 중 11개가 epoch 상한에서 끝나 있었다 → PANP+CPM array 로 adapter 모드 재학습, epoch 3배, 총 157.7 h",
            "PANP CPM 은 6 모델 전부 counts 로 판정 → legacy 우회 플래그 전부 제거(스케일 게이트 6/6), adapt 와 embed 전처리 일치",
            "백본 이동 0 (6/6). 그래도 6/6 이 마지막 epoch 에서 best (수익 체감 구간)",
            "드리프트: CellFM 은 표현이 재구성됨 (linear CKA 0.158, kNN k10 0.138), 나머지 5개는 CKA 0.78 이상",
            "하류(T1_panpcpm) paired Δ Uno C, adapter − frozen: scGPT +0.006 / Geneformer −0.003 / CellFM −0.017 / scFoundation −0.040 / scLong −0.041 / scBERT −0.048 [−0.090, −0.009] p 0.019 → 6/6 개선 없음",
            "한계: SC : array 스텝비 238 : 1 이라 PANP array 는 adapt 스텝의 0.4 % — adapt 단계의 PANP 기여는 분리 측정하지 못한다",
        ],
        tags=["fine-tuning", "side-adapter", "PANP", "CPM", "drift", "Uno C", "GSE21374", "6 FM"],
        sources=dict(doc="reports/panpcpm_stage1/README.md", report_dir="reports/panpcpm_stage1",
                     code="scripts/run_stage1_adapter_panpcpm.sh", worklog="fm/WORKLOG 2026-08-18 — Stage 1 adapt 를 PANP+CPM array 로 재실행"),
        figures=[
            dict(path="results/evaluation/T1_panpcpm/figures/cindex_forest.png",
                 caption="PANP+CPM 입력의 frozen · side-adapter 12 arm 과 기준선의 Uno C 포레스트. scFoundation·Geneformer frozen(0.807·0.799)이 ElasticNet-Cox(0.799)와 같은 자리이고, adapter arm 은 대체로 같은 모델의 frozen 아래에 있다."),
            dict(path="results/evaluation/T1_panpcpm/figures/paired_delta_uno_c.png",
                 caption="ElasticNet-Cox 대비 Δ Uno C (같은 부트스트랩 표본). FM arm 중 우세 0, CellFM frozen·adapter 만 열세 확정, 나머지는 CI 가 0 을 포함."),
        ],
        more_figure_dirs=["results/evaluation/T1_panpcpm/figures"],
        tables=[
            dict(path=T + "2026-08-18_panpcpm_stage1_adapt.csv", source="reports/panpcpm_stage1/summary.json",
                 caption="Stage 1 재학습 요약 (실행 순서대로). 6/6 이 마지막 epoch 에서 best, 백본 이동 0."),
            dict(path=T + "2026-08-18_panpcpm_drift.csv", source="reports/panpcpm_stage1/summary.json",
                 caption="어댑터 드리프트 (Stage 2 Cox 헤드가 받는 105×d 임베딩, frozen 대비)."),
            dict(path=T + "2026-08-18_T1_panpcpm_performance.csv", source="results/evaluation/T1_panpcpm/metrics/performance_summary.csv",
                 caption="T1_panpcpm 표준 평가: arm 별 Uno C · Harrell C · iAUC · IBS, Uno C 내림차순."),
            dict(path=T + "2026-08-18_T1_panpcpm_delta_vs_elasticnet.csv", source="results/evaluation/T1_panpcpm/model_comparisons/paired_delta.csv",
                 caption="ElasticNet-Cox 대비 paired Δ Uno C (부트스트랩 2000).", digits=4),
        ],
    ),
    dict(
        id="2026-08-26-adapter-restructure-block-expansion",
        title="per-block side-adapter 주입 제거 + 블록 확장(LLaMA Pro 식) 구현",
        date="2026-08-26", theme="finetune", kind="method",
        question="per-block side-adapter 가 6/6 에서 이득이 없었을 때, 적응 구조를 어떻게 바꿀 것인가",
        results=[
            "per-block side-adapter 주입 제거: PANP+CPM 재학습에서 6/6 모델이 frozen 대비 하류 Uno C 를 개선하지 못했고, 블록이 가장 많은 CellFM(40개)은 표현이 붕괴 (linear CKA 0.158)",
            "블록 확장 구현: 마지막 백본 블록의 복제본을 readout 직전에 쌓는다. out = x + gate·(Copy(x) − x), gate = 0 이면 6 모델 모두 비트 단위 항등",
            "post-LN 모델(scGPT · Geneformer · scFoundation encoder)과 CellFM 은 zero-init 만으로는 항등이 아니라서 게이트 보간으로 통째로 감쌌다",
            "구현 중 잡은 조용한 실패 2종: deepcopy 가 requires_grad=False 를 물려받아 gate 1개만 학습 / gate 가 CPU 에 생성",
            "규모(scGPT 실측): 백본 50,805,249 / 복제 블록 full 1,577,985 (3.11 %). selftest 244개 통과",
        ],
        tags=["fine-tuning", "block expansion", "LLaMA Pro", "side-adapter", "gate", "6 FM"],
        sources=dict(doc="fm/WORKLOG.md", report_dir=f"{RBD}/2026-08-26_adapter_restructure_block_expansion",
                     code="fm", worklog="fm/WORKLOG 2026-08-26 (2) — 블록 확장(block expansion) 구현, 6파일"),
    ),
    dict(
        id="2026-09-01-cox-head-redesign",
        title="Cox 헤드 재설계 (ridge 기본 · λ nested CV · L-BFGS · Harrell + Uno 병기) + 전수조사 결함 8건",
        date="2026-09-01", theme="finetune", kind="method",
        question="사건 30건 코호트에서 Cox 헤드의 규제·최적화·평가 지표를 어떻게 정해야 수치를 믿을 수 있는가",
        results=[
            "새 규약: ridge 기본(StandardScaler → LinearCox), pca16_ridge, adapter64, legacy 4종. λ 는 nested CV 로만 고른다",
            "선형 Cox + ridge 는 볼록이라 L-BFGS 로 완전 수렴시킨다: AdamW 는 300 / 3,000 / 30,000 epoch 에서 0.80716 / 0.80745 / 0.80735 로 배회, L-BFGS 는 0.80716 을 0.04초에",
            "Harrell C 와 Uno C(IPCW) 병기: 105명 중 75명이 검열이라 Harrell 이 낙관 편향 (실측 차 0.036)",
            "조용한 결함 8건 수정: Breslow 동점 처리 누락(손실 0.202 오차), Uno C 가 sksurv 와 불일치(0.032 → 1e-9), --penalty fixed 최종 모델에 λ 미전달 등",
            "KM 기준선이 out-of-fold 가 아니었던 결함 수정: 기준선 IBS 0.1779 → 0.1793",
            "옛 숫자를 비트 단위로 재현하지는 못한다 (0.8036 → 0.8189) — 규제 적용 방식과 조기중단 기준이 달라졌다",
        ],
        tags=["fine-tuning", "Cox head", "ridge", "nested CV", "L-BFGS", "Uno C", "Harrell C"],
        sources=dict(doc="fm/WORKLOG.md", report_dir=f"{RBD}/2026-09-01_cox_head_redesign",
                     code="fm/bench.py", worklog="fm/WORKLOG 2026-09-01 — Cox 헤드 재설계 + 전수조사"),
    ),
    dict(
        id="2026-09-02-block-expansion-stage1-3",
        title="블록 확장 Stage 1~3 완주: 유의한 개선 없음 (6 모델 × 60 run)",
        date="2026-09-02", theme="finetune", kind="experiment",
        question="블록 확장으로 적응시킨 6 FM 이 frozen 과 ElasticNet-Cox 를 이기는가",
        results=[
            "블록 확장을 6 모델에 적용해 Stage 1(adapt 146.7 h) → 2(embed + Cox) → 3(표준 평가) 완주. 백본 이동 0",
            "Stage 3 Uno C: elasticnet_cox 0.799 > mlp_cox 0.795 > Geneformer[확장] 0.791 > pca16_cox 0.785 > scGPT[확장] 0.779 … CellFM[확장] 0.671 / CellFM[frozen] 0.636. shuffle 0.421, km 0.500 (누수 없음)",
            "FM 12 arm vs ElasticNet-Cox (부트스트랩 2000): 우세 0 / 판정 불가 9 / 열세 3 (CellFM 2, scLong 확장). 가장 가까운 Geneformer[확장] 이 Δ −0.0052 [−0.0772, +0.0690]",
            "블록 확장이 frozen 을 유의하게 이긴 모델 0/6. SSL 손실 개선은 c-index 로 이어지지 않는다 (CellFM val loss −77.7 % 인데 열세)",
            "gate 크기·드리프트로는 하류 성능이 예측되지 않는다: scLong 은 CKA 0.99996 인데 ridge Δ −0.054(최악), Geneformer 는 CKA 0.365 인데 −0.006",
            "per-block 어댑터(0/6) · 블록 확장(0/6) · Cox 헤드 재설계(순위 불변) 세 시도가 같은 자리 — Uno C 0.75~0.80, CI ±0.07~0.09. 남은 설명은 사건 30건이라는 표본 천장",
        ],
        tags=["fine-tuning", "block expansion", "ridge Cox", "Uno C", "ElasticNet-Cox", "drift", "GSE21374", "6 FM"],
        sources=dict(doc="fm/WORKLOG.md", report_dir="results/evaluation/T1_expand",
                     code="scripts/run_stage1_expand_panpcpm.sh", worklog="fm/WORKLOG 2026-09-02 — 블록 확장 Stage 1~3 완주"),
        figures=[
            dict(path="docs/figures/ft_tests/cindex_forest_09_block_expand.png",
                 caption="블록 확장 적응 arm 6개의 Uno C: Geneformer 0.791 > scGPT 0.779 > scFoundation 0.751 > scBERT 0.746 > scLong 0.701 > CellFM 0.671. CI 가 서로 넓게 겹친다."),
            dict(path="results/evaluation/T1_expand/figures/cindex_forest.png",
                 caption="T1_expand 전체 포레스트 (현행판 — 09-03 이후 추가된 GEP·앙상블 arm 포함). 블록 확장 12 arm 은 'prog_emb_expand_*' 행으로, 전부 ElasticNet-Cox 의 CI 띠 안이거나 그 아래다."),
        ],
        tables=[
            dict(path=T + "2026-09-02_T1_expand_performance.csv", source="results/evaluation/T1_expand/metrics/performance_summary.csv",
                 caption="Stage 3 표준 평가 중 블록 확장 12 arm(frozen · 확장, ridge 헤드)과 기준선만 추림. Uno C 내림차순."),
            dict(path=T + "2026-09-02_block_expansion_heads.csv", source="runs/<model>/prog_emb_expand_{frozen,adapter}_*/prognosis.json",
                 caption="Cox 헤드 4종별 frozen vs 블록 확장. prognosis.json 자체 pooled OOF C 라서 위 표의 Uno C 와 값이 다르다."),
            dict(path=T + "2026-09-02_block_expansion_stage1.csv", source="runs/<model>/stage1_expand_panpcpm/adapt_report.json",
                 caption="Stage 1 블록 확장 adapt 요약. val loss 변화는 첫 epoch 대비 best. Geneformer·CellFM 은 마지막 epoch 에서 best (상한)."),
            dict(path=T + "2026-09-02_block_expansion_drift.csv", source="runs/<model>/emb_expand/drift_report.json",
                 caption="블록 확장 임베딩의 frozen 대비 드리프트 (GSE21374 105 샘플)."),
        ],
    ),
    dict(
        id="2026-09-09-finetune-trials-7-8-9-forest",
        title="fine-tuning 시험 7·8·9 C-index 포레스트 (full adapt · side-adapter · 블록 확장)",
        date="2026-09-09", theme="finetune", kind="experiment",
        question="fine-tuning 시험 세 번(7 full adapt · 8 side-adapter · 9 블록 확장)을 같은 형식으로 나란히 보면 어떤가",
        results=[
            "7번 full adapt (T1_fulladapt 신설) Uno C, frozen → full: scGPT 0.734→0.696, scFoundation 0.779→0.630, Geneformer 0.807→0.766, scBERT 0.827→0.812, CellFM 0.597→0.716, scLong 0.638→0.689",
            "세 방식 통합(18 arm, full / side / block): Geneformer 0.766 / 0.794 / 0.791, scBERT 0.812 / 0.707 / 0.746, scGPT 0.696 / 0.752 / 0.779, scFoundation 0.630 / 0.771 / 0.751 — 모델마다 최선 방식이 다르고 CI 가 넓게 겹친다",
            "주의: 7번은 transductive(Stage 1 코퍼스에 평가 코호트 104/105 재등재)이고, scGPT 는 7·8번이 구 readout(-2, L2 없음), 9번만 신 readout → 세 그림의 scGPT 를 가로로 잇지 말 것",
            "7번 수치가 07-31 표(prognosis.json 자체 pooled OOF)와 다른 이유: bench 가 Uno C 를 다시 계산하고, frozen 짝을 08-04 재실행분(prog_frozen_std_ad64)으로 골랐다",
        ],
        tags=["fine-tuning", "full FT", "side-adapter", "block expansion", "forest plot", "Uno C", "GSE21374", "6 FM"],
        sources=dict(doc="fm/WORKLOG.md", report_dir="docs/figures/ft_tests",
                     code="fm/bench.py", worklog="fm/WORKLOG 2026-09-09 — fine-tuning 시험 7·8·9 의 C-index 포레스트"),
        figures=[
            dict(path="docs/figures/ft_tests/cindex_forest_07_08_09_combined.png",
                 caption="통합판 18 arm: 모델별로 full · side_adapter · block_adapter 를 묶어 배치 (모델 순서 = 세 시험 평균 Uno C 내림차순). 어느 모델에서도 세 방식의 CI 가 분리되지 않는다."),
            dict(path="docs/figures/ft_tests/cindex_forest_07_full_adapt.png",
                 caption="7번 full adapt 6 arm: scBERT 0.812 > Geneformer 0.766 > CellFM 0.716 > scGPT 0.696 > scLong 0.689 > scFoundation 0.630."),
            dict(path="docs/figures/ft_tests/cindex_forest_08_side_adapter.png",
                 caption="8번 side-adapter 6 arm: Geneformer 0.794 > scFoundation 0.771 > scGPT 0.752 > scBERT 0.707 > scLong 0.673 > CellFM 0.630."),
            dict(path="docs/figures/ft_tests/cindex_forest_09_block_expand.png",
                 caption="9번 블록 확장 6 arm: Geneformer 0.791 > scGPT 0.779 > scFoundation 0.751 > scBERT 0.746 > scLong 0.701 > CellFM 0.671."),
        ],
        tables=[dict(path=T + "2026-09-09_T1_fulladapt_performance.csv", source="results/evaluation/T1_fulladapt/metrics/performance_summary.csv",
                     caption="7번 full adapt 평가(T1_fulladapt): 모델별 frozen vs full adapt 의 Uno C · Harrell C · iAUC · IBS.")],
    ),
]

# 기존 항목: finetune 주제로 옮길 것 / 태그만 붙일 것
MOVE = """2026-05-14-fewshot-rejection-head 2026-05-22-end2end-ft-3way 2026-05-23-end2end-ft-v2-domainadapter
2026-05-27-prognosis-microarray-adapter 2026-05-27-v3-finetune-emtab-predict 2026-05-31-sc2array-v2-3way
2026-05-31-sc2array-v11-v12-finetune 2026-05-31-test-script-4backbone 2026-06-02-attention-pooling-readout
2026-06-20-batch-adapter-3way 2026-06-29-sc2sc-mil-vs-meanpool 2026-07-01-sc2sc-aggregation-3way
2026-07-08-frozen-vs-full-8runs 2026-07-21-fm-scripts-adapt-prognosis 2026-07-27-fm-adapt-continued-pretraining
2026-08-04-fm-continual-learning-side-adapter 2026-09-29-fm-head-search-c105""".split()
TAG_ONLY = """2026-07-01-rma-vs-zeroed-adapter-ablation 2026-08-14-vmap-e2e 2026-09-07-forest-adapted-cls-vs-gep
2026-09-15-cka-embedding-variants 2026-09-21-ft-genectx-cka""".split()

# 그림 없이 집계 CSV 만 있는 기존 항목에 붙일 표
ADD_TABLES = {
    "2026-12-08-ctxscalar-cox": [
        dict(path="reports/ctxscalar_cox/results.csv",
             columns=["input", "model", "arm", "n", "d", "uno_rep_mean", "uno_rep_sd", "harrell_fold_mean",
                      "uno_pooled_oof", "uno_pooled_ci_lo", "uno_pooled_ci_hi"],
             caption="입력 × 모델 × arm 별 반복 CV C-index 요약 (Uno 반복 평균·SD, Harrell 폴드 평균, pooled OOF Uno 와 CI)."),
    ],
    "2026-10-07-covsel-c105": [
        dict(path="reports/umap_tsne_c105/covsel/tables/cv_results.csv",
             caption="공변량 선택 arm 별 C105 내부 CV 결과와 all_genes · panp_pca100 대비 차."),
        dict(path="reports/umap_tsne_c105/covsel/tables/transfer.csv",
             caption="main105 에서 적합한 모델의 전이: Minnesota 48 Harrell C 와 외부 거부반응 AUROC."),
        dict(path="reports/umap_tsne_c105/covsel/tables/transfer_external.csv",
             caption="외부 거부반응 코호트별 AUROC."),
    ],
    "2026-07-20-fm-multidataset-benchmark": [
        dict(path=f"{RBD}/2026-07-20_fm_multidataset_benchmark/results.csv",
             caption="데이터셋 × 모델별 임베딩 품질 지표 (dead dim, kNN 정확도, silhouette, LOGO AUROC)."),
    ],
    "2026-11-26-valuediff-scgpt-trunc": [
        dict(path="work/valuediff_scgpt_trunc/summary_arms.csv", digits=5,
             columns=["arm", "cls_cos_med_trunc", "one_minus_cos_med_trunc", "knn_ret_mean_trunc",
                      "ctx_cka_deb_med_trunc", "ctx_gene_cos_med_trunc", "ctx_cka_pooled"],
             caption="절단 arm 별 요약 (절단된 세포 기준): CLS cos, kNN 유지율, gene_ctx debiased CKA."),
    ],
    "2026-11-30-gene-rank-arr-bulk": [
        dict(path="work/gene_rank_arr_bulk/results/A_expression_confound.csv",
             caption="A. 유전자 순위 기준(S1~S3)과 발현량의 상관 — 데이터셋 × 모델."),
        dict(path="work/gene_rank_arr_bulk/results/H_s3label_vs_DE.csv",
             caption="H. S3(label) 상위 유전자와 차등발현(DE) 상위 유전자의 겹침."),
    ],
}


def dump(d: dict) -> str:
    return yaml.safe_dump(d, allow_unicode=True, sort_keys=False, width=1000)


def main() -> None:
    for e in ENTRIES:
        for fg in e.get("figures", []):
            assert (SRC / fg["path"]).is_file(), fg["path"]
        for tb in e.get("tables", []):
            assert (ROOT / tb["path"][5:]).is_file(), tb["path"]
        (CAT / f"{e['id']}.yaml").write_text(dump(e))
        print("  +", e["id"])

    for name in MOVE + TAG_ONLY:
        p = CAT / f"{name}.yaml"
        s = p.read_text()
        if name in MOVE:
            s, n = re.subn(r"(?m)^theme:\s*\S+\s*$", "theme: finetune", s)
            assert n == 1, name
        if "fine-tuning" not in s:
            if re.search(r"(?m)^tags:\s*\[", s):
                s = re.sub(r"(?m)^(tags:\s*\[)", r"\1fine-tuning, ", s, count=1)
            else:
                s, n = re.subn(r"(?m)^tags:[ \t]*\n([ \t]*)- ", r"tags:\n\1- fine-tuning\n\1- ", s, count=1)
                assert n == 1, name
        yaml.safe_load(s)
        p.write_text(s)
        print("  ~", name)

    for name, tables in ADD_TABLES.items():
        p = CAT / f"{name}.yaml"
        d = yaml.safe_load(p.read_text())
        if d.get("tables"):
            continue
        for tb in tables:
            assert (SRC / tb["path"]).is_file(), tb["path"]
        p.write_text(p.read_text().rstrip("\n") + "\n" + dump({"tables": tables}))
        print("  t", name)


if __name__ == "__main__":
    main()
