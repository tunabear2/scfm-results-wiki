#!/usr/bin/env python
"""2026-05-01 ~ 2026-07-21 작업을 results_by_date/_build/rows_apr_jul.py 에서 읽어 catalog YAML 로 쓴다.

제목·핵심 결과·출처는 rows 의 기록 그대로(결과는 ';' 로 나눔). theme·질문·태그·figure 캡션만 여기서 붙인다.
사용: .venv/bin/python gen_early.py   (서버 ~/scfm-results-wiki 에서)
"""
import sys
from pathlib import Path

import yaml

DW = Path("/home/tunabear2/DW")
OUT = Path(__file__).resolve().parent / "catalog"
sys.path.insert(0, str(DW / "archive/results_by_date/_build"))
from rows_apr_jul import ROWS  # noqa: E402

PREFIX = [("scGPT/", "archive/scgpt_2026H1/"), ("geneformer/", "archive/geneformer_scripts/"),
          ("fm_scripts/", "archive/fm_scripts/"), ("embed/", "archive/embed/")]
SC = "archive/scgpt_2026H1/data/"
GF = "archive/geneformer_scripts/results/"
FS = "archive/fm_scripts/results/"

T, P, D, F, B, K = "transfer", "preprocessing", "data", "fm", "benchmark", "decks"
E, M, DA, DK = "experiment", "method", "data", "deck"

# key: (theme, kind, 질문, tags)
META = {
 "scgpt_binary_classification_v1": (T, E, "scGPT 를 미세조정하면 거부(B17) 세포와 대조(B25_CTRL) 세포를 구분할 수 있는가", ["scGPT", "거부반응 분류", "cell-level", "fine-tuning", "B17/B25"]),
 "gse147089_rma_fix": (P, E, "GSE147089 RMA 값이 전부 같은 값으로 나온 원인은 무엇이고 어떻게 고치는가", ["GSE147089", "RMA", "버그", "microarray"]),
 "fewshot_rejection_head": (T, E, "동결한 scGPT(pretrain_kidney) CLS 임베딩 위에 헤드만 학습해도 microarray 거부반응을 분류할 수 있는가", ["scGPT", "frozen", "CLS", "거부반응 분류", "microarray"]),
 "domain_shift_7steps": (T, E, "bulk microarray 로 학습한 거부 분류가 scRNA-seq 환자로 넘어갈 때 도메인 차이를 어디까지 줄일 수 있는가", ["scGPT", "domain shift", "array→sc", "ComBat", "CORAL", "DANN", "E-MTAB-12051"]),
 "transformer_dann_augmil": (T, E, "DANN 과 증강 MIL 을 쓴 Transformer 분류기가 선형 분류기보다 array→sc 전이를 잘하는가", ["DANN", "MIL", "Transformer", "array→sc", "거부반응 분류"]),
 "benchmark_v2_v5_p60": (T, E, "25개 이상 방법 중 scRNA 환자 단위 거부 판정에 가장 좋은 집계 방식은 무엇인가", ["scGPT", "p60", "환자 단위 집계", "array→sc", "E-MTAB-12051"]),
 "p60_pipeline": (T, M, "p60(세포별 거부 확률의 60 백분위) 환자 점수를 한 스크립트로 재현할 수 있는가", ["p60", "scGPT", "재현", "E-MTAB-12051"]),
 "data_preprocess_audit": (P, E, "학습용 microarray 와 평가용 scRNA pseudobulk 의 분포 차이가 전이 실패의 원인인가, pseudo-count 변환으로 메울 수 있는가", ["RMA", "pseudobulk", "pseudo-count", "GSE36059", "GSE147089", "E-MTAB-12051"]),
 "bin_values_gene_filter": (P, E, "scGPT binning 뒤 microarray 와 pseudobulk 의 bin 분포는 어떻게 다르고, 어떤 유전자 집합을 써야 하는가", ["scGPT", "binning", "유전자 필터", "RMA", "pseudobulk"]),
 "end2end_ft_3way": (T, E, "scGPT 를 어디까지 풀어 학습해야(전부 / 마지막 2층 / 동결) array→sc 거부 분류가 좋아지는가", ["scGPT", "fine-tuning", "frozen", "array→sc", "거부반응 분류"]),
 "end2end_ft_v2_domainadapter": (T, E, "DomainAdapter 와 fold 별 pos_weight 를 넣으면 scRNA 테스트 성능이 오르는가", ["scGPT", "DomainAdapter", "fine-tuning", "array→sc"]),
 "domain_transfer_py": (T, E, "scRNA 를 pseudobulk 로 합쳐 넣는 것과 세포 단위로 넣는 것 중 어느 쪽이 전이에 유리한가", ["pseudobulk", "cell-level", "scGPT", "array→sc"]),
 "scgpt_training_data_h5ad": (P, DA, "두 microarray 코호트를 scGPT 학습 입력 하나로 합치고 낮은 값을 0 으로 만들면 scRNA 분포에 얼마나 가까워지는가", ["scGPT", "zeroing", "GSE36059", "GSE147089", "학습 데이터"]),
 "v3_finetune_emtab_predict": (T, E, "microarray 로 미세조정한 scGPT(v3)가 E-MTAB-12051 환자 16명의 거부를 맞히는가", ["scGPT", "fine-tuning", "E-MTAB-12051", "predict-cell", "array→sc"]),
 "prognosis_microarray_adapter": (T, M, "동결 scGPT 위에 microarray→SC 어댑터와 예후 헤드만 학습하는 엔진을 어떻게 구성하는가", ["scGPT", "adapter", "PrognosisHead", "frozen", "predict-cell"]),
 "distribution_viz_minmax": (P, E, "RMA · zeroing · min-max 중 어느 전처리가 microarray 를 scRNA pseudobulk 분포에 가장 가깝게 만드는가", ["RMA", "zeroing", "min-max", "pseudobulk", "분포 비교"]),
 "sc_to_microarray_v1_v2": (T, M, "scRNA 로 학습해 microarray 에서 한 번만 평가하는 설계를 누수 없이 어떻게 짜는가", ["sc→array", "누수 차단", "scGPT", "encoder-mode"]),
 "sc2array_v2_3way": (T, E, "sc→array 전이에서 encoder 를 풀수록(full/last_n/freeze) 외부 성능이 오르는가", ["sc→array", "scGPT", "fine-tuning", "frozen"]),
 "sc2array_v3_benchmark912": (T, E, "frozen 임베딩과 도메인 정렬 조합 912개 중 sc→array 전이가 되는 것이 있는가", ["sc→array", "scGPT", "도메인 정렬", "벤치마크"]),
 "sc2array_v4_genespace": (T, E, "scGPT 임베딩 대신 유전자 공간(pseudobulk → 도메인별 z)에서 선형 모델을 쓰면 전이가 되는가", ["sc→array", "gene-space", "pseudobulk", "logistic regression"]),
 "sc2array_v5_readout": (T, E, "scGPT readout(cls/mean/max 등)을 바꾸면 sc→array 전이가 유전자 공간을 넘는가", ["sc→array", "scGPT", "readout", "CLS"]),
 "sc2array_v6_v8_signature": (T, E, "거부 시그니처 유전자와 scGPT 유전자 임베딩 투영으로 sc→array 천장을 올릴 수 있는가", ["sc→array", "거부 시그니처", "gene embedding", "scGPT"]),
 "sc2array_v9_v10_pure_embedding": (T, E, "시그니처 없이 순수 scGPT 임베딩만으로 sc→array 전이는 어디까지 가능한가", ["sc→array", "scGPT", "임베딩", "quantile 정렬"]),
 "sc2array_v11_v12_finetune": (T, E, "MLM 이어학습이나 미세조정 범위를 바꾸면 sc→array 예후 전이가 좋아지는가", ["sc→array", "scGPT", "MLM", "fine-tuning"]),
 "prognosis_final_archive": (T, M, "sc→array 탐색 결과를 권고 모델 한 스크립트로 정리하면 성능은 얼마인가", ["sc→array", "scGPT", "prognosis_final", "정리"]),
 "test_script_4backbone": (T, E, "frozen / MIL / finetune / MIL+finetune 네 구성 중 sc 16샘플 → microarray 627 전이가 되는 것이 있는가", ["sc→array", "scGPT", "MIL", "fine-tuning"]),
 "sc2array_goal_exp1_18": (T, E, "microarray 라벨 없이 sc→array 외부 AUROC 0.80 이상이 가능한가", ["sc→array", "co-training", "zero-shot", "scGPT"]),
 "emtab_cell_qc": (T, E, "E-MTAB-12051 세포 QC 가 sc↔array 전이에 도움이 되는가", ["E-MTAB-12051", "cell QC", "sc→array", "self-training"]),
 "adapter8000_predictcell_qc": (T, E, "adapter_8000 모델이 QC 한 E-MTAB 세포에서 환자 거부를 맞히는가, 세포→환자 집계는 무엇이 좋은가", ["scGPT", "adapter_8000", "predict-cell", "E-MTAB-12051", "p60"]),
 "negative_control_gse39582": (T, E, "거부와 무관한 데이터(대장암)와 랜덤 라벨로 돌려도 같은 성능이 나오는가 — 0.776/0.875 는 진짜 신호인가", ["음성 대조", "GSE39582", "랜덤 라벨", "scGPT", "RMA"]),
 "mc_dropout_sweep": (T, E, "predict-cell 의 MC-dropout 비율을 바꾸면 환자 순위가 흔들리는가", ["MC-dropout", "predict-cell", "scGPT", "강건성"]),
 "kidney_vs_human_backbone": (T, E, "신장 특화 백본(pretrain_kidney)과 범용 백본(pretrain_human) 중 어느 쪽이 scRNA 환자로 전이되는가", ["scGPT", "pretrain_kidney", "pretrain_human", "백본 비교", "array→sc"]),
 "attention_pooling_readout": (T, E, "CLS 대신 attention pooling readout 을 쓰면 교차 도메인 성능이 오르는가", ["scGPT", "attention pooling", "readout", "CLS", "array→sc"]),
 "kidney_geo_manifest": (D, DA, "확보한 kidney GEO 31 시리즈는 유형별로 무엇이고 샘플은 몇 개인가", ["GEO", "kidney", "매니페스트", "microarray", "scRNA-seq"]),
 "adapter8000_kidney_sc5_run1_run2": (T, E, "adapter_8000 이 E-MTAB 외 kidney scRNA 5개 데이터셋에서도 작동하는가, 공통 유전자로 재학습하면 달라지는가", ["scGPT", "adapter_8000", "predict-cell", "GSE195719", "GSE145927"]),
 "kidney_microarray_24_rma": (D, DA, "kidney microarray 24개 시리즈를 같은 RMA 절차로 다시 정량할 수 있는가", ["RMA", "microarray", "r_affy", "kidney", "진단 라벨"]),
 "nr_rejection_labeling_19": (D, DA, "22개 시리즈에서 NR/Rejection 이진 라벨을 붙일 수 있는 샘플은 몇 개인가", ["라벨링", "NR/Rejection", "microarray", "GEO", "재등재"]),
 "predictcell_combined25": (T, E, "scRNA 6개 데이터셋 25명을 합치면 predict-cell 성능은 얼마인가", ["predict-cell", "25환자", "scGPT", "E-MTAB-12051", "GSE195719"]),
 "pbmc_blood_gse17": (D, DA, "혈액/PBMC 이식 데이터 17개 시리즈를 학습에 쓸 수 있게 정량·라벨링할 수 있는가", ["PBMC", "혈액", "RMA", "GSE190329", "라벨링"]),
 "union19_logo_intersect18": (T, E, "학습 microarray 를 19개 시리즈로 늘리면 scRNA 환자 전이가 좋아지는가", ["scGPT", "LOGO", "데이터 확장", "array→sc", "E-MTAB-12051"]),
 "batch_adapter_3way": (T, E, "배치 어댑터로 in-domain 성능을 올리면 교차 도메인 성능도 오르는가", ["batch adapter", "scGPT", "array→sc", "in-domain vs cross-domain"]),
 "minmax_merge6_platform_map": (P, DA, "플랫폼이 다른 microarray 시리즈를 공통 유전자로 합치면 유전자가 몇 개 남는가", ["min-max", "플랫폼", "probe→gene", "microarray", "공통 유전자"]),
 "merged7_to_sc6_predictcell": (T, E, "합친 microarray 학습셋 7종 중 어느 것이 scRNA 6개 데이터셋으로 가장 잘 전이되는가", ["scGPT", "array→sc", "predict-cell", "학습셋 구성", "GSE195719"]),
 "pbmc_bc_backbone_gse190329": (T, E, "혈액 백본(pretrain_bc)으로 PBMC microarray 를 학습하면 PBMC scRNA(GSE190329) 거부를 맞히는가", ["scGPT", "pretrain_bc", "PBMC", "GSE190329", "array→sc"]),
 "msl_1200_to_8000": (T, E, "scGPT 입력 길이(max_seq_len)를 1200 에서 8000 으로 늘리면 전이 천장이 오르는가", ["scGPT", "max_seq_len", "array→sc", "E-MTAB-12051"]),
 "four_way_matrix_m1_m4": (T, E, "sc→array · sc→sc · array→sc · array→array 네 방향 중 거부 예측이 되는 방향은 어디인가", ["4-방향", "sc→array", "array→sc", "scGPT", "GSE195719", "GSE53605"]),
 "sc_to_sc_pooled_balanced": (T, E, "scRNA 데이터셋을 합쳐 균형 있게 학습하면 처음 보는 scRNA 데이터셋의 점수 치우침이 고쳐지는가", ["sc→sc", "scGPT", "통합 학습", "p60"]),
 "sc2sc_mil_vs_meanpool": (T, E, "sc→sc 환자 분류에서 Attention-MIL 이 평균 풀링보다 나은가", ["sc→sc", "MIL", "mean pooling", "누수", "교란"]),
 "kpmp_negative_control": (D, DA, "이식과 무관한 신장 scRNA 음성 대조군을 어디서 확보할 수 있는가", ["KPMP", "음성 대조", "CELLxGENE", "scRNA-seq"]),
 "sc2sc_aggregation_3way": (T, E, "sc→sc 에서 세포 단위 · 평균 풀링 · MIL 중 어느 집계 단위가 좋은가", ["sc→sc", "집계 단위", "MIL", "25환자"]),
 "rma_vs_zeroed_adapter_ablation": (P, E, "RMA 값을 그대로 쓰는 것과 낮은 값을 0 으로 만드는 것 중 어느 쪽이 scRNA 로 전이되는가, 어댑터는 필요한가", ["zeroing", "RMA", "adapter ablation", "scGPT", "E-MTAB-12051"]),
 "sc25_frozen_nested_lopo": (T, E, "scRNA 25명의 frozen 임베딩만으로 환자를 빼고 검증(LOPO)하면 거부를 맞히는가", ["sc→sc", "LOPO", "frozen", "교란", "batch"]),
 "adapter_retrybest": (T, E, "최고 성능 adapter 설정(msl 8000)을 다시 돌려도 같은 결과가 나오는가", ["scGPT", "adapter_8000", "재현", "predict-cell", "25환자"]),
 "geneformer_v2_pipeline": (F, M, "scGPT 용 adapter+head 파이프라인을 Geneformer-V2 백본으로 옮길 수 있는가", ["Geneformer", "V2", "adapter", "predict-cell", "파이프라인"]),
 "best_micro2sc_3factors": (T, E, "49개 미세조정 런 중 최고 array→sc 결과는 무엇이고 그 성능을 만든 요인은 무엇인가", ["scGPT", "adapter_8000", "array→sc", "재현", "요인 분석"]),
 "geneformer_raw_vs_zeroed": (P, E, "Geneformer-V2 에서 raw RMA 학습과 zeroed RMA 학습 중 어느 쪽이 scRNA 로 전이되는가", ["Geneformer", "zeroing", "RMA", "array→sc", "predict-cell"]),
 "scgpt_raw_vs_zeroed": (P, E, "scGPT 에서도 zeroing 이 raw RMA 보다 전이에 유리한가(Geneformer 대조)", ["scGPT", "zeroing", "RMA", "array→sc", "25환자"]),
 "fm_strategy_deck": (K, DK, "파운데이션 모델 활용 전략을 어떻게 설명할 것인가", ["발표", "FM 전략", "pptx"]),
 "frozen_vs_full_8runs": (T, E, "백본 동결과 전체 미세조정 중 어느 쪽이 도메인 안 · 도메인 사이에서 유리한가", ["scGPT", "frozen", "full fine-tuning", "array→sc", "sc→array"]),
 "snakemake_pipeline": (D, M, "raw 데이터 유형을 자동으로 알아내 h5ad 까지 만드는 전처리 파이프라인을 만들 수 있는가", ["Snakemake", "전처리", "RMA", "파이프라인", "conda"]),
 "fm_embedding_scripts_7": (F, M, "FM 7종의 임베딩을 같은 테스트셋에서 뽑으면 거부 조건을 얼마나 구분하는가", ["6 FM", "CellPLM", "임베딩", "Geneformer", "scFoundation", "scGPT"]),
 "scgpt_flashattn_bug": (F, E, "scGPT 임베딩이 실행마다 달라지는 원인은 무엇인가", ["scGPT", "flash-attn", "버그", "attention"]),
 "cellfm_torch_port": (F, M, "MindSpore 로 된 CellFM 을 PyTorch 로 옮겨도 수치가 같은가", ["CellFM", "PyTorch 이식", "MindSpore", "검증"]),
 "fm_multidataset_benchmark": (B, E, "6개 FM 임베딩이 5개 데이터셋에서 모두 추출되고 생물학적 축을 구분하는가", ["6 FM", "벤치마크", "Geneformer", "zheng68k", "음성 대조"]),
 "promad_kidney_full": (D, DA, "PROMAD kidney 전체를 확보해 다른 소스와 같은 형식으로 맞출 수 있는가", ["PROMAD", "kidney", "전처리 표준화", "microarray"]),
 "fm_scripts_adapt_prognosis": (B, E, "6개 FM 을 같은 adapt+prognosis 틀로 돌리면 거부 예측 성능 순서는 어떻게 되는가", ["6 FM", "Geneformer", "scFoundation", "CellPLM", "거부반응 분류", "predict-cell"]),
}

# key: [(DW 기준 경로, 캡션)]
FIGS = {
 "data_preprocess_audit": [
  (SC + "compare_datasets_violin.png", "발현값 분포 비교. microarray RMA(627 샘플)는 NR·Rejection 모두 중앙값 6.2 로 0 이 없고, E-MTAB-12051 pseudobulk(16 샘플)는 중앙값 1.1·하위 25 % 가 0 이다."),
  (SC + "violin_per_sample_stats.png", "샘플별 통계. microarray 는 평균 발현 약 6.2·변동계수 약 0.3, pseudobulk 는 평균 약 2·변동계수 약 1.1 로 두 도메인이 완전히 갈린다."),
  (SC + "violin_global_distribution.png", "전체 값 분포(그룹당 5만 개 표본). merged_rma 는 2~15 범위에 종 모양, E-MTAB 는 0 에 몰려 있다."),
  (SC + "violin_merged_rma_breakdown.png", "merged_rma 안의 코호트 차이. 평균 발현이 GSE36059 약 6.24, GSE147089 약 6.44 로 라벨(NR/Rejection)보다 데이터셋에 따라 갈린다."),
  (SC + "violin_top10_variable_genes.png", "공통 유전자 중 변동 상위 10개. MYH2·CA3·ACTA1 등이 microarray 에서는 높고 E-MTAB pseudobulk 에서는 낮아, 변동 대부분이 도메인 차이다."),
 ],
 "scgpt_training_data_h5ad": [
  (SC + "scatter_scgpt_training_vs_microarray.png", "원래 RMA 평균과 scGPT 학습 데이터 평균(21,463 유전자). RMA 5 이하를 0 으로 만든 구간만 아래로 꺾이고 나머지는 y=x 위에 있다(Spearman 0.997)."),
  (SC + "scatter_pseudobulk_vs_scgpt_training.png", "scGPT 학습 데이터와 scRNA pseudobulk 의 유전자 평균(공통 17,736). Pearson 0.702, Spearman 0.736."),
  (SC + "scatter_scrna_vs_scgpt_training.png", "scGPT 학습 데이터와 scRNA 세포 평균(공통 17,736). Pearson 0.449, Spearman 0.738 — 세포 평균은 대부분 0 근처에 눌려 있다."),
 ],
 "distribution_viz_minmax": [
  (SC + "scatter_pseudobulk_vs_rma_v3.png", "RMA 그대로와 scRNA pseudobulk 의 유전자 평균(공통 17,736). Pearson 0.746, Spearman 0.738."),
  (SC + "scatter_pseudobulk_vs_minmax_v3.png", "min-max 스케일 뒤. Pearson 0.740, Spearman 0.737 — 0 근처에 점이 몰린다."),
  (SC + "scatter_pseudobulk_vs_zeroed_v3.png", "RMA 5 이하를 0 으로 만든 뒤. Pearson 0.702, Spearman 0.736 — 세 전처리 모두 순위 상관은 같고 Pearson 만 조금 달라진다."),
  (SC + "scatter_scrna_vs_microarray_v3.png", "microarray RMA 평균과 scRNA 세포 평균(공통 17,736). Pearson 0.562, Spearman 0.739."),
  (SC + "scatter_cell_sample_nonzero.png", "세포 × 샘플 전체 조합(53,628 세포 × 627 샘플)에서 비영 유전자 평균 비교. Pearson 0.658, Spearman 0.645(20만 표본)."),
 ],
 "nr_rejection_labeling_19": [
  ("data/raw/kidney/dataset_label_table.png", "kidney microarray 시리즈별 샘플 수와 NR/Rejection 라벨. 4,050 샘플 중 2,179개(NR 1,209 / Rejection 970)에 라벨이 붙었고, 겹치는 3개 시리즈는 쓰지 않았다."),
 ],
 "geneformer_raw_vs_zeroed": [
  (GF + "raw_vs_zeroed_auroc.png", "Geneformer-V2 array→SC 전이. in-domain CV 는 raw 0.666 / zeroed 0.680 으로 비슷하지만 E-MTAB-12051 은 0.083 → 0.500, GSE195719 는 0.500 → 1.000 으로 zeroed 만 회복한다."),
  (GF + "predict_score_raw_vs_zeroed.png", "환자별 p60 점수. raw 학습은 모든 환자가 약 0.488 로 사실상 상수이고, zeroed 학습은 약 0.43 근처에서 조금 벌어진다."),
  (GF + "combined25_raw_vs_zeroed.png", "scRNA 6개 코호트 25명(거부 12 / 비거부 13)을 합친 점수. 25명 AUROC raw 0.372, zeroed 0.609. 데이터셋마다 점수 높이가 달라 합친 AUROC 에는 배치 차이가 섞인다."),
  (GF + "combined25_bar_raw_vs_zeroed.png", "25명 점수를 높은 순으로 정렬. zeroed 학습에서 상위에 거부 환자가 더 많이 온다."),
  (GF + "rejection_zeroed/training_summary.png", "zeroed 학습의 5-fold 검증 AUROC. 평균 0.680 ± 0.024."),
 ],
 "fm_scripts_adapt_prognosis": [
  (FS + "scgpt/predict_cell_E_MTAB_12051_p60.png", "scGPT predict-cell, E-MTAB-12051 16명. 환자별 p60 거부 확률과 ROC(AUC 0.9167). 점수 차이는 작지만 순위로 거부 환자가 갈린다."),
  (FS + "geneformer/predict_cell_E_MTAB_12051_p60.png", "Geneformer predict-cell, E-MTAB-12051 16명. AUC 0.8125. 전 환자 점수가 0.9 이상으로 몰려 있다."),
 ],
}
MORE = {
 "geneformer_raw_vs_zeroed": ["archive/geneformer_scripts/results"],
 "fm_scripts_adapt_prognosis": ["archive/fm_scripts/results"],
 "distribution_viz_minmax": [],
}


def remap(p: str) -> str:
    for a, b in PREFIX:
        if p.startswith(a):
            return b + p[len(a):]
    return p


def main() -> None:
    rows = [r for r in ROWS if "2026-05-01" <= r[0] <= "2026-07-21"]
    missing = [r[1] for r in rows if r[1] not in META]
    extra = set(META) - {r[1] for r in rows}
    if missing or extra:
        sys.exit(f"META 불일치: 없음 {missing} / 남음 {sorted(extra)}")
    n_fig = 0
    for date, key, name, result, source, paths in rows:
        theme, kind, question, tags = META[key]
        tid = f"{date}-{key.replace('_', '-')}"
        results = [s.strip() for s in result.split(";") if s.strip()]
        src = {}
        folder = f"archive/results_by_date/{date}_{key}"
        if (DW / folder).is_dir():
            src["report_dir"] = folder
        for p in paths:
            q = remap(p)
            if q.endswith((".py", ".sh", ".R")) and (DW / q).is_file():
                src["code"] = q
                break
        src["worklog"] = source
        figs = []
        for path, cap in FIGS.get(key, []):
            if not (DW / path).is_file():
                sys.exit(f"figure 없음: {path}")
            figs.append({"path": path, "caption": cap})
        n_fig += len(figs)
        doc = {"id": tid, "title": name, "date": date, "theme": theme, "kind": kind, "question": question,
               "results": results, "tags": tags, "sources": src, "figures": figs}
        more = [d for d in MORE.get(key, []) if (DW / d).is_dir()]
        if more:
            doc["more_figure_dirs"] = more
        (OUT / f"{tid}.yaml").write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False, width=1000))
    print(f"{len(rows)}건 작성, 대표 figure {n_fig}장")


if __name__ == "__main__":
    main()
