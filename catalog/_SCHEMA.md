# 카탈로그 항목 형식 (작업 1개 = YAML 1개)

파일명: `<date>-<slug>.yaml` (예: `2026-12-03-pseudosc-cox.yaml`). slug 는 영문 소문자·하이픈.

```yaml
id: 2026-12-03-pseudosc-cox        # 파일명과 동일
title: "raw vs pseudo-cell Cox C-index (pseudosc_cox)"   # 작업 타이틀, 한국어 (고유명·코드명은 영어 그대로)
date: 2026-12-03                    # 시작일
updated: 2026-12-08                 # 후속 작업이 있었으면 마지막 날짜, 없으면 생략
theme: survival                     # 아래 theme 목록 중 하나
kind: experiment                    # experiment | deck | data | method
question: "한 문장: 무엇을 알아보려 했나"
results:                            # 핵심 결과 2~5개, 수치 포함, 기록에 적힌 그대로 (지어내지 말 것)
  - "..."
tags: [scGPT, Cox, GSE21374]        # 모델·데이터셋·기법 3~8개
sources:
  doc: docs/PSEUDOSC_COX.md         # 있으면. DW 기준 상대경로
  report_dir: reports/pseudosc_cox  # 있으면
  code: scripts/analysis/pseudosc_cox   # 있으면
  worklog: "2026-12-03 — 성능 검증 우선: ..."   # WORKLOG.md 의 '## ' 제목(앞부분)
figures:                            # 대표 figure 최대 8개, 중요한 순서. PNG/JPG 만. DW 기준 상대경로, 실제 존재 확인 필수
  - path: reports/pseudosc_cox/cindex_forest_plain.png
    caption: "이 그림이 보여주는 것과 읽어낼 결과 한두 문장"
more_figure_dirs: [reports/pseudosc_cox]   # 나머지 figure 가 있는 디렉토리 (갤러리로 접어서 표시). 없으면 생략
tables:                             # 결과 표 (선택). CSV/TSV 를 작업 페이지에 표로 싣는다. 집계 표만 — 샘플·환자·세포 단위 행 금지
  - path: reports/pseudosc_cox/summary.csv   # DW 기준 상대경로, 또는 wiki:tables/<파일> (gen_tables.py 가 JSON 등에서 집계한 것)
    caption: "이 표가 보여주는 것"
    columns: [arm, uno_c]           # 선택: 이 열만, 이 순서로
    rename: {uno_c: "Uno C"}        # 선택: 열 이름 바꾸기
    digits: 3                       # 선택: 소수 자릿수 (기본 3)
    max_rows: 100                   # 선택: 행 상한 (기본 100)
    source: runs/…/prognosis.json   # 선택: wiki:tables 표의 원자료 위치
```

theme 목록:
- transfer       : array ↔ scRNA 도메인 전이·거부반응 분류 실험 (2026-05 ~ 07, 생존 모델링 이전)
- fm             : FM 별 스크립트·이식·버그·임베딩 추출 검증
- finetune       : fine-tuning·헤드 설계 — frozen 대비 full FT / side-adapter / 블록 확장, 분류·Cox 헤드 비교
- benchmark      : 6 FM 예후 예측 벤치마크, 헤드 탐색, 고정 벤치마크, frozen/finetune 비교
- survival       : 생존(Cox) 모델링 방법 — GEP/GSPP/shared-w/extscore/pseudosc_cox/ctxscalar 등
- sensitivity    : 입력 성질 → 임베딩 민감도 계측 — inputsens, modsens, depth/sparsity, detcell, refdist, pseudo-cell 분해
- structure      : 임베딩 구조·해부 — CKA, UMAP/t-SNE, 예후 부분공간, anatomy, 안정성(scLENS/scICE), 유전자 순위
- preprocessing  : microarray/bulk → FM 입력 변환 — PANP, zeroing, value mapping(vmap), 전처리 사다리
- singlecell     : 단일세포 클러스터링·이식 PBMC/조직 데이터 분석
- data           : 데이터 수집·코호트 구성·정량 파이프라인(GEO 조사, 다운로드, STAR/kallisto)
