#!/usr/bin/env python
"""pseudosc_cox 주 결과 표: raw vs 코호트 크기 pseudo-cell(환자별 평균) Uno C → tables/2026-12-05_pseudosc_cox_cindex.csv"""
import os
from pathlib import Path
import pandas as pd
DW = Path(os.environ.get("DW_ROOT", "/home/tunabear2/DW")) / "reports/pseudosc_cox"
OUT = Path(__file__).resolve().parent / "tables" / "2026-12-05_pseudosc_cox_cindex.csv"
NAME = {"expr": "발현 (ridge Cox)", "scgpt": "scGPT", "geneformer": "Geneformer", "scbert": "scBERT", "scfoundation": "scFoundation", "sclong": "scLong", "cellfm": "CellFM"}
rows = {k: {"feature": v} for k, v in NAME.items()}
for ds in ("gse21374", "gse112927"):
    raw = pd.read_csv(DW / ds / "results_raw.csv")
    raw = raw[(raw.arm == "raw") & raw.feature.isin(NAME)].drop_duplicates("feature", keep="last").set_index("feature")
    co = pd.read_csv(DW / f"{ds}_cohort" / "cohort_results.csv")
    co = co[(co["head"] == "ridgeall") & (co.readout == "meanrisk")].drop_duplicates("feature", keep="last").set_index("feature")
    for k in NAME:
        rows[k][f"{ds}_raw"] = f"{raw.loc[k, 'uno_rep_mean']:.3f}"
        rows[k][f"{ds}_pc"] = f"{co.loc[k, 'uno_rep_mean']:.3f}"
        rows[k][f"{ds}_delta"] = f"{co.loc[k, 'uno_rep_mean'] - raw.loc[k, 'uno_rep_mean']:+.3f}"
        rows[k][f"{ds}_p"] = f"{co.loc[k, 'p_perm']:.2f}"
pd.DataFrame(rows.values()).to_csv(OUT, index=False)
print(pd.DataFrame(rows.values()).to_string())
