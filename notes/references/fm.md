# Foundation model

## 이 연구에서 쓰는 6개 FM

서지 정보는 PubMed 기준(scBERT 는 PubMed 미등재라 Crossref 기준), 2026-12-17 확인.

| 모델 | 저자 (연도) | 제목 | 저널 | DOI · PMID | 인용할 곳 · 메모 |
|---|---|---|---|---|---|
| scGPT | Cui H, Wang C, Maan H, … Wang B (2024) | scGPT: toward building a foundation model for single-cell multi-omics using generative AI | Nat Methods 21(8):1470–1480 | [10.1038/s41592-024-02201-0](https://doi.org/10.1038/s41592-024-02201-0) · PMID 38409223 | 3,300만 세포 사전학습 |
| Geneformer | Theodoris CV, Xiao L, Chopra A, … Ellinor PT (2023) | Transfer learning enables predictions in network biology | Nature 618(7965):616–624 | [10.1038/s41586-023-06139-9](https://doi.org/10.1038/s41586-023-06139-9) · PMID 37258680 | 원 논문(약 3,000만 세포, rank 입력) |
| Geneformer V2 | Chen H, Venkatesh MS, Ortega JG, … Theodoris CV (2024) | Quantized multi-task learning for context-specific representations of gene network dynamics | bioRxiv (preprint) | [10.1101/2024.08.16.608180](https://doi.org/10.1101/2024.08.16.608180) · PMID 39229018 | 실제로 쓰는 V2-104M 의 출처(약 1억 300만 세포). 투고 전 정식 출판 여부 재확인 |
| scFoundation | Hao M, Gong J, Zeng X, … Zhang X, Song L (2024) | Large-scale foundation model on single-cell transcriptomics | Nat Methods 21(8):1481–1491 | [10.1038/s41592-024-02305-7](https://doi.org/10.1038/s41592-024-02305-7) · PMID 38844628 | 5,000만 세포, 약 2만 유전자 |
| CellFM | Zeng Y, Xie J, Shangguan N, … Yang Y (2025) | CellFM: a large-scale foundation model pre-trained on transcriptomics of 100 million human cells | Nat Commun 16(1):4679 | [10.1038/s41467-025-59926-5](https://doi.org/10.1038/s41467-025-59926-5) · PMID 40393991 | 1억 세포, 8억 파라미터, MindSpore(이 연구는 PyTorch 이식판 사용) |
| scBERT | Yang F, Wang W, Wang F, … Yao J (2022) | scBERT as a large-scale pretrained deep language model for cell type annotation of single-cell RNA-seq data | Nat Mach Intell 4:852–866 | [10.1038/s42256-022-00534-z](https://doi.org/10.1038/s42256-022-00534-z) | Performer 구조 |
| scLong | Bai D, Mo S, Zhang R, … Xie P, Xing E (2026) | scLong: a billion-parameter foundation model for capturing long-range gene context in single-cell transcriptomics | Nat Commun 17(1) | [10.1038/s41467-026-69102-y](https://doi.org/10.1038/s41467-026-69102-y) · PMID 41639087 | 4,800만 세포, 전 유전자 약 28,000개 self-attention, GO 그래프 결합. article number 미확인 |

## 그 밖의 FM · 평가 논문

| 저자 (연도) | 제목 | 저널 | DOI · PMID | 인용할 곳 · 메모 |
|---|---|---|---|---|
| Noh J, Shin Y, Kim M, Oh M (2026) | Annotation-free phenotype prediction using knowledge-augmented clustering from single-cell RNA sequencing data | Brief Bioinform 27(4):bbag395 | [10.1093/bib/bbag395](https://doi.org/10.1093/bib/bbag395) · [PMID 42476548](https://pubmed.ncbi.nlm.nih.gov/42476548/) | [scCap 인용 메모 · BibTeX](../paper/index.md#sccap) — 발현량 기반 군집을 scGPT 임베딩으로 조정했을 때 세 데이터셋 모두에서 평균 AUROC 최고(Fig. 2a) |
