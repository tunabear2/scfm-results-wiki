#!/usr/bin/env python
"""catalog/*.yaml → docs/ (MkDocs Material) 생성기.

사용:  .venv/bin/python build_site.py            # docs/ 와 mkdocs.yml 재생성
       .venv/bin/mkdocs serve                     # 로컬 미리보기
새 작업 추가: catalog/ 에 YAML 하나 추가(_SCHEMA.md 참고) 후 다시 실행.
docs/ 는 전부 생성물이므로 직접 고치지 않는다.
"""
from __future__ import annotations

import hashlib
import html
import os
import shutil
import sys
from collections import defaultdict
from pathlib import Path

import yaml
from PIL import Image

ROOT = Path(__file__).resolve().parent
SRC = Path(os.environ.get("DW_ROOT", "/home/tunabear2/DW"))
CATALOG = ROOT / "catalog"
DOCS = ROOT / "docs"
CACHE = ROOT / ".imgcache"  # 변환한 이미지 재사용 (docs/ 를 지워도 유지)

FULL_W, THUMB_W = 1800, 520
MAX_MORE = 40  # 작업당 '나머지 figure' 갤러리 상한
IMG_EXT = {".png", ".jpg", ".jpeg"}

THEMES = {
    "transfer": ("도메인 전이·거부반응 분류", "array ↔ scRNA 전이, 거부반응 분류 실험 (2026-05 ~ 07, 생존 모델링 이전 단계)"),
    "fm": ("FM 구현·검증", "FM 별 스크립트, 이식, 버그, 임베딩 추출 검증"),
    "benchmark": ("예후 예측 벤치마크", "6 FM 예후 예측 성능, 헤드 탐색, 고정 벤치마크, FM 구현·적응"),
    "survival": ("생존(Cox) 모델링", "GEP · GSPP · shared-w · extscore · pseudo-cell Cox 등 생존 모델 방법"),
    "sensitivity": ("입력 민감도 계측", "입력 성질(depth · 희소성 · 모달리티)이 임베딩을 얼마나 움직이는가"),
    "structure": ("임베딩 구조·해부", "CKA · UMAP/t-SNE · 예후 부분공간 · 안정성 · 유전자 순위"),
    "preprocessing": ("입력 전처리·변환", "microarray/bulk → FM 입력: PANP · zeroing · value mapping"),
    "singlecell": ("단일세포 분석", "단일세포 클러스터링, 이식 PBMC·조직 데이터"),
    "data": ("데이터·코호트", "GEO 조사, 다운로드, 정량 파이프라인, 코호트 구성"),
    "decks": ("발표 자료", "랩미팅 · 세미나 · 학회 덱과 포스터"),
}
KINDS = {"experiment": "실험", "deck": "발표 자료", "data": "데이터", "method": "방법·구현"}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def md_cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def convert(src: Path, width: int) -> Path | None:
    """src 이미지를 width 이하 webp 로 변환해 캐시 경로를 돌려준다."""
    st = src.stat()
    key = hashlib.sha1(f"{src}|{st.st_mtime_ns}|{st.st_size}|{width}".encode()).hexdigest()[:16]
    out = CACHE / f"{key}.webp"
    if not out.exists():
        try:
            im = Image.open(src)
            im.load()
        except Exception as e:  # 깨진 이미지
            print(f"  ! 이미지 열기 실패 {src}: {e}", file=sys.stderr)
            return None
        if im.mode not in ("RGB", "RGBA"):
            im = im.convert("RGBA" if "A" in im.getbands() or im.mode == "P" else "RGB")
        if im.width > width:
            im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
        CACHE.mkdir(exist_ok=True)
        im.save(out, "WEBP", quality=86, method=4)
    return out


def place(src: Path, task_id: str, n: int, tag: str) -> tuple[str, str] | None:
    """(full, thumb) — docs 기준 상대경로."""
    full, thumb = convert(src, FULL_W), convert(src, THUMB_W)
    if not full or not thumb:
        return None
    d = DOCS / "assets" / "fig" / task_id
    d.mkdir(parents=True, exist_ok=True)
    stem = f"{tag}{n:02d}_{src.stem}"[:80]
    shutil.copyfile(full, d / f"{stem}.webp")
    shutil.copyfile(thumb, d / f"{stem}.t.webp")
    return f"assets/fig/{task_id}/{stem}.webp", f"assets/fig/{task_id}/{stem}.t.webp"


def load() -> list[dict]:
    tasks, problems = [], []
    for f in sorted(CATALOG.glob("*.yaml")):
        t = yaml.safe_load(f.read_text())
        if not isinstance(t, dict):
            problems.append(f"{f.name}: YAML 이 dict 가 아님")
            continue
        t["id"] = f.stem
        t["date"] = str(t.get("date", ""))[:10]
        t["updated"] = str(t["updated"])[:10] if t.get("updated") else None
        if t.get("theme") not in THEMES:
            problems.append(f"{f.name}: theme '{t.get('theme')}' 없음 → data 로 처리")
            t["theme"] = "data"
        t["kind"] = t.get("kind") if t.get("kind") in KINDS else "experiment"
        t["results"] = [str(r) for r in (t.get("results") or [])]
        t["tags"] = [str(x) for x in (t.get("tags") or [])]
        t["sources"] = t.get("sources") or {}
        figs = []
        for fg in t.get("figures") or []:
            p = SRC / str(fg.get("path", ""))
            if p.is_file() and p.suffix.lower() in IMG_EXT:
                figs.append({"src": p, "rel": str(fg["path"]), "caption": str(fg.get("caption", ""))})
            else:
                problems.append(f"{f.name}: figure 없음 {fg.get('path')}")
        t["figures"] = figs
        tasks.append(t)
    for p in problems:
        print("  !", p, file=sys.stderr)
    return tasks


def more_figures(t: dict) -> tuple[list[Path], int]:
    used = {fg["src"].resolve() for fg in t["figures"]}
    found: list[Path] = []
    for d in t.get("more_figure_dirs") or []:
        base = SRC / str(d)
        if base.is_dir():
            found += [p for p in sorted(base.rglob("*")) if p.suffix.lower() in IMG_EXT and p.resolve() not in used]
    seen, uniq = set(), []
    for p in found:
        if p.resolve() not in seen:
            seen.add(p.resolve())
            uniq.append(p)
    return uniq[:MAX_MORE], len(uniq)


def fig_html(full: str, thumb: str, caption: str, up: str, gallery: str, big: bool) -> str:
    img = full if big else thumb
    return (
        f'<figure class="{"rf-key" if big else "rf-thumb"}">'
        f'<a class="glightbox" href="{up}{esc(full)}" data-gallery="{esc(gallery)}" '
        f'data-description="{esc(caption)}">'
        f'<img src="{up}{esc(img)}" alt="{esc(caption)}" loading="lazy"></a>'
        f"<figcaption>{esc(caption)}</figcaption></figure>"
    )


def task_page(t: dict) -> str:
    up = "../../"
    name, _ = THEMES[t["theme"]]
    L = ["---", f"title: {yaml.safe_dump(t['title'], allow_unicode=True, default_style=chr(34)).strip()}"]
    if t["tags"]:
        L.append("tags:")
        L += [f"  - {yaml.safe_dump(x, allow_unicode=True, default_style=chr(34)).strip()}" for x in t["tags"]]
    L += ["---", "", f"# {t['title']}", ""]
    when = t["date"] + (f" → {t['updated']}" if t["updated"] and t["updated"] != t["date"] else "")
    L.append(
        f'<p class="rf-meta"><span>{esc(when)}</span><span><a href="index.html">{esc(name)}</a></span>'
        f"<span>{KINDS[t['kind']]}</span><span>figure {len(t['figures'])}장</span></p>\n"
    )
    if t.get("question"):
        L += ['!!! question "질문"', f"    {t['question']}", ""]
    if t["results"]:
        L += ["## 핵심 결과", ""] + [f"- {r}" for r in t["results"]] + [""]
    if t["placed"]:
        L += ["## 결과 figure", ""]
        for i, (fg, (full, thumb)) in enumerate(t["placed"], 1):
            L.append(fig_html(full, thumb, f"Fig {i}. {fg['caption']}", up, t["id"], True))
            L.append(f'<p class="rf-src">원본: <code>{esc(fg["rel"])}</code></p>\n')
    if t["more_placed"]:
        extra = f" (전체 {t['more_total']}장 중 {len(t['more_placed'])}장 표시)" if t["more_total"] > len(t["more_placed"]) else ""
        L += [f'??? note "나머지 figure {len(t["more_placed"])}장{extra}"', "", '    <div class="rf-grid">']
        for p, (full, thumb) in t["more_placed"]:
            L.append("    " + fig_html(full, thumb, str(p.relative_to(SRC)), up, t["id"] + "-more", False))
        L += ["    </div>", ""]
    s = t["sources"]
    rows = [(k, s.get(v)) for k, v in [("문서", "doc"), ("결과 디렉토리", "report_dir"), ("코드", "code"), ("WORKLOG 항목", "worklog")] if s.get(v)]
    if rows:
        L += ["## 출처", "", "| 종류 | 위치 (DW 기준) |", "|---|---|"]
        L += [f"| {k} | `{md_cell(v)}` |" for k, v in rows]
        L.append("")
    return "\n".join(L)


def card(t: dict, up: str, here_theme: str | None = None) -> str:
    href = (f"{t['id']}.html" if here_theme == t["theme"] else f"{up}themes/{t['theme']}/{t['id']}.html")
    thumb = f'<img src="{up}{esc(t["placed"][0][1][1])}" alt="" class="rf-noglb" loading="lazy">' if t["placed"] else '<span class="rf-noimg">figure 없음</span>'
    first = t["results"][0] if t["results"] else (t.get("question") or "")
    tags = "".join(f"<i>{esc(x)}</i>" for x in t["tags"][:5])
    return (
        f'<a class="rf-card" href="{href}"><span class="rf-card-img">{thumb}</span><span class="rf-card-body">'
        f'<span class="rf-card-date">{esc(t["date"])} · {esc(THEMES[t["theme"]][0])} · figure {len(t["figures"])}</span>'
        f'<span class="rf-card-title">{esc(t["title"])}</span><span class="rf-card-text">{esc(first)}</span>'
        f'<span class="rf-tags">{tags}</span></span></a>'
    )


def table(tasks: list[dict], up: str, here_theme: str | None = None) -> list[str]:
    L = ["| 날짜 | 작업 | 핵심 결과 | figure |", "|---|---|---|---|"]
    for t in tasks:
        href = f"{t['id']}.md" if here_theme == t["theme"] else f"{up}themes/{t['theme']}/{t['id']}.md"
        first = t["results"][0] if t["results"] else ""
        L.append(f"| {t['date']} | [{md_cell(t['title'])}]({href}) | {md_cell(first)} | {len(t['figures'])} |")
    return L


def main() -> None:
    tasks = load()
    if not tasks:
        sys.exit("catalog/ 에 항목이 없습니다")
    if DOCS.exists():
        shutil.rmtree(DOCS)
    (DOCS / "stylesheets").mkdir(parents=True)
    shutil.copyfile(ROOT / "theme" / "extra.css", DOCS / "stylesheets" / "extra.css")

    for t in tasks:
        t["placed"] = []
        for i, fg in enumerate(t["figures"], 1):
            r = place(fg["src"], t["id"], i, "k")
            if r:
                t["placed"].append((fg, r))
        more, t["more_total"] = more_figures(t)
        t["more_placed"] = []
        for i, p in enumerate(more, 1):
            r = place(p, t["id"], i, "m")
            if r:
                t["more_placed"].append((p, r))

    tasks.sort(key=lambda t: (t["updated"] or t["date"], t["id"]), reverse=True)
    by_theme = defaultdict(list)
    for t in tasks:
        by_theme[t["theme"]].append(t)
    n_fig = sum(len(t["placed"]) for t in tasks)

    for t in tasks:
        d = DOCS / "themes" / t["theme"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{t['id']}.md").write_text(task_page(t))

    for key, (name, desc) in THEMES.items():
        ts = by_theme.get(key, [])
        d = DOCS / "themes" / key
        d.mkdir(parents=True, exist_ok=True)
        L = [f"# {name}", "", desc, "", f"작업 {len(ts)}건 · 대표 figure {sum(len(t['placed']) for t in ts)}장", ""]
        L += ['<div class="rf-cards">'] + [card(t, "../../", key) for t in ts] + ["</div>", ""]
        (d / "index.md").write_text("\n".join(L))

    # 홈
    L = ["---", "hide:", "  - toc", "---", "", "# scFM 예후 연구 — 작업·결과 지도", "",
         "작업 타이틀과 결과 figure 를 짝지어 모아 둔 곳입니다. 논문 figure 후보를 고르거나 다음 계획을 세울 때 여기서 찾습니다.", "",
         f"작업 **{len(tasks)}건** · 대표 figure **{n_fig}장** · 기간 {min(t['date'] for t in tasks)} – {max(t['updated'] or t['date'] for t in tasks)}", "",
         "[전체 타임라인](timeline.md){ .md-button .md-button--primary } [Figure 갤러리](gallery.md){ .md-button } [태그로 찾기](tags.md){ .md-button }", "",
         "## 주제별", "", '<div class="rf-themes">']
    for key, (name, desc) in THEMES.items():
        ts = by_theme.get(key, [])
        L.append(f'<a class="rf-theme" href="themes/{key}/index.html"><strong>{esc(name)}</strong><span>{esc(desc)}</span><em>작업 {len(ts)}건</em></a>')
    L += ["</div>", "", "## 최근 작업", "", '<div class="rf-cards">'] + [card(t, "") for t in tasks[:9]] + ["</div>", ""]
    (DOCS / "index.md").write_text("\n".join(L))

    # 타임라인
    L = ["# 전체 타임라인", "", "마지막 작업일 기준 최신순.", ""]
    months = defaultdict(list)
    for t in tasks:
        months[(t["updated"] or t["date"])[:7]].append(t)
    for m in sorted(months, reverse=True):
        L += [f"## {m}", ""] + table(months[m], "") + [""]
    (DOCS / "timeline.md").write_text("\n".join(L))

    # 갤러리
    L = ["---", "hide:", "  - toc", "---", "", "# Figure 갤러리", "",
         f"대표 figure {n_fig}장. 그림을 누르면 크게 보이고, 아래 제목을 누르면 해당 작업으로 갑니다.", ""]
    for key, (name, _) in THEMES.items():
        ts = [t for t in by_theme.get(key, []) if t["placed"]]
        if not ts:
            continue
        L += [f"## {name}", "", '<div class="rf-grid">']
        for t in ts:
            for fg, (full, thumb) in t["placed"]:
                L.append(
                    f'<figure class="rf-thumb"><a class="glightbox" href="{esc(full)}" data-gallery="g-{key}" '
                    f'data-description="{esc(t["title"] + " — " + fg["caption"])}"><img src="{esc(thumb)}" alt="" loading="lazy"></a>'
                    f'<figcaption><a href="themes/{key}/{t["id"]}.html">{esc(t["title"])}</a><br>{esc(fg["caption"])}</figcaption></figure>'
                )
        L += ["</div>", ""]
    (DOCS / "gallery.md").write_text("\n".join(L))

    (DOCS / "tags.md").write_text("# 태그로 찾기\n\n모델 · 데이터셋 · 기법 이름별 작업 목록.\n\n<!-- material/tags -->\n")

    nav = [{"홈": "index.md"}, {"타임라인": "timeline.md"}, {"Figure 갤러리": "gallery.md"}, {"태그": "tags.md"}]
    for key, (name, _) in THEMES.items():
        items = [f"themes/{key}/index.md"] + [{t["title"]: f"themes/{key}/{t['id']}.md"} for t in by_theme.get(key, [])]
        nav.append({name: items})
    cfg = yaml.safe_load((ROOT / "theme" / "mkdocs.base.yml").read_text())
    cfg["nav"] = nav
    (ROOT / "mkdocs.yml").write_text(
        "# build_site.py 가 theme/mkdocs.base.yml + catalog 로 생성. 직접 고치지 말 것.\n"
        + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=200)
    )
    size = sum(p.stat().st_size for p in (DOCS / "assets").rglob("*") if p.is_file()) / 1e6 if (DOCS / "assets").exists() else 0
    print(f"작업 {len(tasks)}건, 대표 figure {n_fig}장, 갤러리 figure {sum(len(t['more_placed']) for t in tasks)}장, 이미지 {size:.0f} MB")


if __name__ == "__main__":
    main()
