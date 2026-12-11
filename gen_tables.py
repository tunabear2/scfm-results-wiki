#!/usr/bin/env python
"""DW 의 JSON·CSV 결과에서 위키용 집계 표(tables/*.csv)를 만든다.

사용:  .venv/bin/python gen_tables.py
catalog YAML 의 `tables: - path: wiki:tables/<파일>` 이 이 산출물을 가리킨다.
환자·샘플 단위 행은 싣지 않는다(모델·arm 단위 집계만).
"""
from __future__ import annotations

import csv
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = Path(os.environ.get("DW_ROOT", "/home/tunabear2/DW"))
OUT = ROOT / "tables"
RUNS = SRC / "work" / "runs"
EVAL = SRC / "work" / "results" / "evaluation"

MODELS = ["scgpt", "geneformer", "scbert", "scfoundation", "sclong", "cellfm"]
NAME = {"scgpt": "scGPT", "geneformer": "Geneformer", "scbert": "scBERT",
        "scfoundation": "scFoundation", "sclong": "scLong", "cellfm": "CellFM",
        "geneformer_v2": "Geneformer"}


def jload(p: Path):
    return json.loads(p.read_text()) if p.is_file() else None


def write(name: str, header: list[str], rows: list[list]) -> None:
    OUT.mkdir(exist_ok=True)
    keep = [i for i in range(len(header)) if any(str(r[i]) != "" for r in rows)]  # 전부 빈 열은 뺀다
    header, rows = [header[i] for i in keep], [[r[i] for i in keep] for r in rows]
    with (OUT / name).open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"  {name}: {len(rows)} 행")


def f(x, nd=3):
    if x is None or x == "":
        return ""
    try:
        return f"{float(x):.{nd}f}"
    except (TypeError, ValueError):
        return str(x)


def ci(lo, hi, nd=3):
    return f"{f(lo, nd)}–{f(hi, nd)}" if lo is not None and hi is not None else ""


# ── 07-30: zeroedmm frozen 생존 (runs/survival) ──────────────────────────────
def t_0730():
    rows = []
    order = [("pca16_baseline", "PCA-16 (기준선)")] + [(f"{m}_frozen", NAME[m]) for m in MODELS]
    for stem, label in order:
        d = jload(RUNS / "survival" / f"{stem}.json")
        if not d:
            continue
        m = d["metrics"]
        pc = m["pooled_c_index"]
        rows.append([label, d["features"]["n_components"], f(pc["value"], 4), ci(pc["ci_low"], pc["ci_high"]),
                     f(m["fold_mean"]), f(m["fold_std"]), f(m["shuffled_control"]["mean"]), m["n_patients"], m["n_events"]])
    rows.sort(key=lambda r: -float(r[2]))
    write("2026-07-30_frozen_pooled_oof.csv",
          ["모델", "입력 차원", "pooled OOF C", "95% CI", "폴드 평균", "폴드 SD", "셔플 대조 평균", "환자 수", "사건 수"], rows)


# ── 07-31: 3-Stage (prog_frozen / prog_adapted / stage1_external) ───────────
def prog_row(model: str, arm: str):
    d = jload(RUNS / model / arm / "prognosis.json")
    if not d:
        return None
    dis = d["discrimination"]
    po = dis["pooled_oof"]
    lo, hi = (po.get("ci") or [None, None])[:2]
    tp = d.get("time_prediction") or {}
    ibs = (tp.get("brier") or {}).get("integrated_brier")
    head = d.get("head") or {}
    return {"c": po.get("point"), "lo": lo, "hi": hi, "ibs": ibs,
            "auc": (dis.get("time_dependent_auc") or {}).get("mean_auc"),
            "shuf": (dis.get("shuffled_control") or {}).get("mean"),
            "ad": head.get("adapter_dim"), "pca": head.get("pca_within_fold")}


def t_0731():
    arms = [("prog_frozen", "frozen"), ("prog_adapted", "self-adapt (GSE21374 자기 발현)"),
            ("prog_emb_stage1_external_ad0", "Stage 1 외부 적응, 선형 헤드"),
            ("prog_emb_stage1_external_ad64", "Stage 1 외부 적응, 어댑터 64 헤드")]
    rows = []
    for m in MODELS:
        for arm, label in arms:
            r = prog_row(m, arm)
            if r:
                rows.append([NAME[m], label, f(r["c"]), ci(r["lo"], r["hi"]), f(r["auc"]), f(r["ibs"], 4), f(r["shuf"])])
    write("2026-07-31_three_stage_pooled_oof.csv",
          ["모델", "arm", "pooled OOF C", "95% CI", "시간의존 AUC 평균", "IBS", "셔플 대조 평균"], rows)

    rows = []
    for m in MODELS:
        d = jload(RUNS / m / "stage1_external" / "adapt_report.json")
        if not d:
            continue
        tc, wc = d["train_config"], d["weight_change"]
        rows.append([NAME[m], tc["epochs"], d["best_epoch"], tc["lr"], tc["batch_size"], f(d["best_val_loss"], 4),
                     wc.get("n_scalars_changed"), wc.get("n_scalars_total")])
    write("2026-07-31_stage1_external_adapt.csv",
          ["모델", "epochs", "best epoch", "lr", "batch", "best val loss", "바뀐 파라미터 수", "전체 파라미터 수"], rows)


# ── 08-05: side-adapter Stage 1·2 ───────────────────────────────────────────
DRIFT_KEYS = [("cosine_median", "cos 중앙"), ("relative_l2_median", "상대 L2"), ("knn_k10", "kNN k10"),
              ("knn_k30", "kNN k30"), ("pairwise_spearman", "쌍거리 Spearman"), ("linear_cka", "linear CKA"),
              ("std_ratio_median", "std 비"), ("gate_median", "gate 중앙"), ("gate_max", "gate 최대")]


def norm_drift(dr: dict) -> dict:
    """drift_report.json(중첩 키)을 summary.json 과 같은 평평한 키로."""
    if "cosine_median" in dr:
        return dr
    g = lambda a, b: dr[a].get(b) if isinstance(dr.get(a), dict) else None
    gl = dr.get("gates")
    if isinstance(gl, list) and gl and all(isinstance(x, (int, float)) for x in gl):
        s = sorted(gl)
        dr = {**dr, "gates": {"median": s[len(s) // 2] if len(s) % 2 else (s[len(s) // 2 - 1] + s[len(s) // 2]) / 2, "max": s[-1]}}
    return {"cosine_median": g("cosine", "median"), "relative_l2_median": g("relative_l2", "median"),
            "knn_k10": g("knn_retention", "k10"), "knn_k30": g("knn_retention", "k30"),
            "pairwise_spearman": dr.get("pairwise_distance_spearman"), "linear_cka": dr.get("linear_cka"),
            "std_ratio_median": g("per_dim", "std_ratio_median"),
            "gate_median": g("gates", "median"), "gate_max": g("gates", "max")}


def drift_rows(getter):
    rows = []
    for m in MODELS:
        dr = getter(m)
        dr = norm_drift(dr) if dr else dr
        if dr:
            rows.append([NAME[m]] + [f(dr.get(k)) for k, _ in DRIFT_KEYS])
    return rows


def adapt_rows(tag: str):
    rows = []
    for m in MODELS:
        d = jload(RUNS / m / tag / "adapt_report.json")
        if not d:
            continue
        tc, wc, ad = d["train_config"], d["weight_change"], d.get("adapter") or {}
        hist = d.get("history") or []
        first = hist[0]["val_loss"] if hist else None
        best = d["best_val_loss"]
        imp = f"{(best - first) / first * 100:+.1f}%" if first else ""
        gates = ad.get("gates") or {}
        gate = f(next(iter(gates.values())), 4) if len(gates) == 1 else ""
        rows.append([NAME[m], tc["lr"], tc["batch_size"], ad.get("n_trainable_scalars"),
                     f(ad.get("trainable_fraction"), 4) if ad.get("trainable_fraction") is not None else "",
                     f"{d['best_epoch']}/{tc['epochs'] - 1}", f(first, 4), f(best, 4), imp, gate,
                     wc.get("backbone_tensors_moved")])
    return rows


ADAPT_HEAD = ["모델", "lr", "batch", "학습 파라미터 수", "학습 비율", "best/마지막 epoch", "첫 epoch val loss",
              "best val loss", "val loss 변화", "gate", "백본 이동 텐서"]


def t_0805():
    rows = []
    for m in MODELS:
        for head, label in [("ad0", "선형"), ("pca16ad0", "PCA16 + 선형"), ("ad64", "어댑터 64")]:
            a = prog_row(m, f"prog_emb_adapter_frozen_{head}")
            b = prog_row(m, f"prog_emb_adapter_adapter_{head}")
            if a and b:
                rows.append([NAME[m], label, f(a["c"]), ci(a["lo"], a["hi"]), f(b["c"]), ci(b["lo"], b["hi"]),
                             f"{b['c'] - a['c']:+.3f}"])
    write("2026-08-05_side_adapter_pooled_oof.csv",
          ["모델", "Cox 헤드", "frozen C", "frozen 95% CI", "adapter C", "adapter 95% CI", "차 (adapter − frozen)"], rows)
    write("2026-08-05_side_adapter_drift.csv", ["모델"] + [h for _, h in DRIFT_KEYS],
          drift_rows(lambda m: (jload(RUNS / m / "emb_adapter" / "drift_report.json") or {}).get("drift")))
    write("2026-08-05_side_adapter_stage1.csv", ADAPT_HEAD, adapt_rows("stage1_adapter"))


# ── 08-18: PANP+CPM side-adapter ────────────────────────────────────────────
def perf_rows(evdir: str, keep):
    p = EVAL / evdir / "metrics" / "performance_summary.csv"
    rows = []
    for r in csv.DictReader(p.open()):
        if not keep(r):
            continue
        rows.append([r["arm"], r["model_category"], f(r["uno_c"]), ci(r["uno_c_ci_low"], r["uno_c_ci_high"]),
                     f(r["harrell_c"]), f(r["iauc"]), f(r["ibs"], 4), r["n"], r["n_events"]])
    rows.sort(key=lambda r: -float(r[2]))
    return rows


PERF_HEAD = ["arm", "분류", "Uno C", "95% CI", "Harrell C", "iAUC", "IBS", "환자 수", "사건 수"]


def t_0818():
    s = jload(SRC / "reports" / "panpcpm_stage1" / "summary.json")
    rows = []
    for m in s["order"]:
        a = s["adapt"][m]
        rows.append([NAME[m], a["epochs"], a["batch_size"], f"{a['best_epoch']}/{a['epochs'] - 1}",
                     f(a["best_val_loss"], 5), a["adapter_scalars"], f"{a['trainable_fraction'] * 100:.2f}%",
                     a["backbone_tensors_moved"], f(a["min_per_epoch_median"], 1), f(a["hours_total"], 1)])
    write("2026-08-18_panpcpm_stage1_adapt.csv",
          ["모델", "epochs", "batch", "best/마지막 epoch", "best val loss", "어댑터 파라미터 수", "학습 비율",
           "백본 이동 텐서", "분/epoch (중앙)", "총 시간 (h)"], rows)
    write("2026-08-18_panpcpm_drift.csv", ["모델"] + [h for _, h in DRIFT_KEYS],
          drift_rows(lambda m: s["drift"].get(m)))
    write("2026-08-18_T1_panpcpm_performance.csv", PERF_HEAD, perf_rows("T1_panpcpm", lambda r: True))
    rows = []
    for r in csv.DictReader((EVAL / "T1_panpcpm" / "model_comparisons" / "paired_delta.csv").open()):
        if r["metric"] == "uno_c":
            verdict = "열세" if r["inferior"] == "True" else ("우세" if r["superior"] == "True" else "판정 불가")
            rows.append([r["model_a"], f"{float(r['delta']):+.4f}", ci(r["ci_low"], r["ci_high"], 4), r["p_two_sided"], verdict])
    rows.sort(key=lambda r: -float(r[1]))
    write("2026-08-18_T1_panpcpm_delta_vs_elasticnet.csv",
          ["arm", "Δ Uno C (arm − ElasticNet-Cox)", "95% CI", "p (양측)", "판정"], rows)


# ── 09-02: 블록 확장 Stage 1~3 ──────────────────────────────────────────────
BASE = {"elasticnet_cox", "mlp_cox", "pca16_cox", "pcacv_cox", "rsf", "clinical_cox", "km", "shuffle"}


def t_0902():
    write("2026-09-02_block_expansion_stage1.csv", ADAPT_HEAD, adapt_rows("stage1_expand_panpcpm"))
    write("2026-09-02_block_expansion_drift.csv", ["모델"] + [h for _, h in DRIFT_KEYS],
          drift_rows(lambda m: (jload(RUNS / m / "emb_expand" / "drift_report.json") or {}).get("drift")))
    write("2026-09-02_T1_expand_performance.csv", PERF_HEAD,
          perf_rows("T1_expand", lambda r: "prog_emb_expand" in r["arm"] or r["arm"] in BASE))
    rows = []
    for m in MODELS:
        for head, label in [("ridge", "ridge (기본)"), ("pca16_ridge", "PCA16 + ridge"),
                            ("adapter64", "어댑터 64"), ("legacy", "legacy (고정 λ + 조기중단)")]:
            a = prog_row(m, f"prog_emb_expand_frozen_{head}")
            b = prog_row(m, f"prog_emb_expand_adapter_{head}")
            if a and b and a["c"] is not None and b["c"] is not None:
                rows.append([NAME[m], label, f(a["c"]), f(b["c"]), f"{b['c'] - a['c']:+.3f}"])
    if rows:
        write("2026-09-02_block_expansion_heads.csv",
              ["모델", "Cox 헤드", "frozen pooled OOF C", "블록 확장 pooled OOF C", "차 (확장 − frozen)"], rows)


# ── 09-09: full adapt (T1_fulladapt) ────────────────────────────────────────
def t_0909():
    rows = []
    for r in csv.DictReader((EVAL / "T1_fulladapt" / "metrics" / "performance_summary.csv").open()):
        kind = "full adapt (Stage 1 외부)" if "stage1_external" in r["arm"] else "frozen"
        rows.append([NAME.get(r["model_name"], r["model_name"]), kind, f(r["uno_c"]),
                     ci(r["uno_c_ci_low"], r["uno_c_ci_high"]), f(r["harrell_c"]), f(r["iauc"]), f(r["ibs"], 4)])
    rows.sort(key=lambda r: (r[0], r[1] != "frozen"))
    write("2026-09-09_T1_fulladapt_performance.csv",
          ["모델", "arm", "Uno C", "95% CI", "Harrell C", "iAUC", "IBS"], rows)


if __name__ == "__main__":
    for fn in (t_0730, t_0731, t_0805, t_0818, t_0902, t_0909):
        fn()
