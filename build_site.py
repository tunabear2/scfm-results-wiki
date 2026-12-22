#!/usr/bin/env python
"""catalog/*.yaml → docs/ (MkDocs Material) 생성기.

사용:  .venv/bin/python build_site.py            # docs/ 와 mkdocs.yml 재생성
       .venv/bin/mkdocs serve                     # 로컬 미리보기
새 작업 추가: catalog/ 에 YAML 하나 추가(_SCHEMA.md 참고) 후 다시 실행.
docs/ 는 전부 생성물이므로 직접 고치지 않는다.
"""
from __future__ import annotations

import csv
import ast
import hashlib
import html
import os
import re
import shutil
import io
import sys
import tokenize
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
MAX_ROWS = 100  # 표 1개당 행 상한
# 환자·샘플·세포 단위 행이 든 표는 싣지 않는다 (공개 사이트)
ROW_ID_COLS = {"sample_id", "patient_id", "sample", "patient", "gsm", "cell", "cell_id", "barcode", "subject", "subject_id"}

THEMES = {
    "fm": ("FM 구현", "FM 별 스크립트 · 이식 · 임베딩 추출 · 구현 검증"),
    "rejection": ("장기 이식 거부반응 classifier test", "거부반응 분류기 실험"),
    "survival": ("장기 이식 생존 예측 테스트", "이식 후 생존(graft loss) 예측 실험"),
    "livecode": ("실시간 코드 체크", "지금 돌리고 있는 작업의 코드를 그대로 올려 확인하는 곳 (선별 전)"),
}
PAGES = ROOT / "pages"  # 주제 탭 안의 코드 페이지 정의: pages/<theme>/<이름>.yaml (형식은 modality/*.yaml 과 같다)
MODALITY = ROOT / "modality"  # 모달리티별 전처리 코드 페이지 정의 (YAML 1개 = 페이지 1개)
STRIPPED = ROOT / ".stripped"  # 주석을 지운 코드 사본 (검증용, git 제외)
MODALITY_NAME = "모달리티"
NOTES = ROOT / "notes"  # 손으로 쓰는 글 탭: notes/<key>/*.md 를 docs/<key>/ 로 그대로 옮긴다 (index.md 필수)
NOTE_SECTIONS = {
    "paper": ("논문 작업", "원고 구성 · figure 계획 · 진행 상태"),
    "references": ("참고 문헌", "인용할 문헌을 주제별로 정리"),
}
MODALITY_DESC = "Microarray · Bulk · Single-cell 별 전처리 순서와 코드"
LANG = {".py": "python", ".r": "r", ".sh": "bash", ".smk": "python", ".yaml": "yaml", ".yml": "yaml"}
SECRET = re.compile(  # 자격증명처럼 보이는 것만: 긴 문자열 리터럴 대입, 알려진 키 접두사 (모델의 pad_token 등은 해당 없음)
    r"""(?i)(api[_-]?key|secret|passw(or)?d|(access|auth|hf|bearer)[_-]?token)\s*[=:]\s*['"][^'"\s]{12,}['"]"""
    r"""|\b(sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}|hf_[A-Za-z0-9]{20,}|AKIA[A-Z0-9]{16})\b""")

KINDS = {"experiment": "실험", "deck": "발표 자료", "data": "데이터", "method": "방법·구현"}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def md_cell(s) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


_NUM = re.compile(r"[-+]?\d*\.\d+(?:[eE][-+]?\d+)?|[-+]?\d+[eE][-+]?\d+")


def fmt_cell(v: str, digits: int) -> str:
    v = str(v).strip()
    if not _NUM.fullmatch(v):
        return v
    x = float(v)
    if x != 0 and abs(x) < 10 ** (-digits):
        return f"{x:.2e}"
    out = f"{x:+.{digits}f}" if v.startswith("+") else f"{x:.{digits}f}"
    return out if len(out) < len(v) else v


def load_table(spec: dict, fname: str, problems: list[str]) -> dict | None:
    """catalog 의 tables 항목 1개 → {header, rows, caption, rel, total}. CSV/TSV 만."""
    raw = str(spec.get("path", ""))
    p = ROOT / raw[5:] if raw.startswith("wiki:") else SRC / raw
    if not p.is_file() or p.suffix.lower() not in {".csv", ".tsv"}:
        problems.append(f"{fname}: table 없음 {raw}")
        return None
    with p.open(newline="") as f:
        rows = [r for r in csv.reader(f, delimiter="\t" if p.suffix.lower() == ".tsv" else ",") if r]
    if len(rows) < 2:
        problems.append(f"{fname}: table 비어 있음 {raw}")
        return None
    header, body = [h.strip() for h in rows[0]], rows[1:]
    cols = spec.get("columns")
    if cols:
        missing = [c for c in cols if c not in header]
        if missing:
            problems.append(f"{fname}: table {raw} 에 열 없음 {missing}")
        idx = [header.index(c) for c in cols if c in header]
        header = [header[i] for i in idx]
        body = [[r[i] if i < len(r) else "" for i in idx] for r in body]
    if {h.lower() for h in header} & ROW_ID_COLS:
        problems.append(f"{fname}: table {raw} 는 샘플 단위 열이 있어 제외")
        return None
    ren = spec.get("rename") or {}
    digits = int(spec.get("digits", 3))
    total = len(body)
    body = body[: int(spec.get("max_rows", MAX_ROWS))]
    return {
        "header": [str(ren.get(h, h)) for h in header],
        "rows": [[fmt_cell(c, digits) for c in r] for r in body],
        "caption": str(spec.get("caption", "")),
        "rel": ("scfm-results-wiki/" + raw[5:]) if raw.startswith("wiki:") else raw,
        "source": str(spec.get("source", "")),
        "total": total,
    }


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
            problems.append(f"{f.name}: theme '{t.get('theme')}' 없음 → 건너뜀")
            continue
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
        t["tables"] = [x for x in (load_table(sp, f.name, problems) for sp in t.get("tables") or []) if x]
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


def _squeeze(lines: list[str]) -> str:
    """주석을 지워 비게 된 줄은 버리고, 빈 줄은 한 줄로 줄인다."""
    out: list[str] = []
    for ln in lines:
        ln = ln.rstrip()
        if ln or (out and out[-1]):
            out.append(ln)
    while out and not out[-1]:
        out.pop()
    return "\n".join(out)


def _ast_nodoc(src: str, keep_module_doc: bool) -> str:
    tree = ast.parse(src)
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if keep_module_doc and isinstance(node, ast.Module):
                continue
            b = node.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
                node.body = b[1:] or [ast.Pass()]
    return ast.dump(tree)


def strip_python(src: str) -> str:
    """# 주석과 docstring 제거. docstring 을 뺀 AST 가 같지 않으면 중단."""
    keep_mod = False  # 모듈 docstring 도 지운다 (__doc__ 를 도움말로 쓰는 파일은 도움말 문구만 빠진다)
    lines = src.split("\n")
    cuts: dict[int, int] = {}
    for tok in tokenize.generate_tokens(io.StringIO(src).readline):
        if tok.type == tokenize.COMMENT and not (tok.start[0] == 1 and tok.string.startswith("#!")):
            cuts[tok.start[0]] = tok.start[1]
    drop: set[int] = set()
    for node in ast.walk(ast.parse(src)):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if keep_mod and isinstance(node, ast.Module):
                continue
            b = node.body
            if b and isinstance(b[0], ast.Expr) and isinstance(b[0].value, ast.Constant) and isinstance(b[0].value.value, str):
                if len(b) == 1:  # 본문이 docstring 뿐이면 그대로 둔다
                    continue
                drop.update(range(b[0].lineno, b[0].end_lineno + 1))
    out = []
    for i, ln in enumerate(lines, 1):
        if i in drop:
            continue
        if i in cuts:
            ln = ln[: cuts[i]]
            if not ln.strip():
                continue
        out.append(ln)
    res = _squeeze(out)
    if _ast_nodoc(res, keep_mod) != _ast_nodoc(src, keep_mod):
        sys.exit("strip_python: 주석 제거 후 AST 가 달라짐")
    return res


def strip_hash(src: str, shell: bool) -> str:
    """R · bash 의 # 주석 제거. 따옴표 안의 # 는 건드리지 않는다. bash 는 단어 첫 글자인 # 만 주석이다."""
    out, i, n, q = [], 0, len(src), ""
    while i < n:
        c = src[i]
        if q:
            out.append(c)
            if c == "\\" and q != "'" and i + 1 < n and (shell or q != "`"):
                out.append(src[i + 1]); i += 2; continue
            if c == "\\" and q == "'" and not shell and i + 1 < n:
                out.append(src[i + 1]); i += 2; continue
            if c == q:
                q = ""
            i += 1; continue
        if c == "\\" and i + 1 < n:
            out.append(c); out.append(src[i + 1]); i += 2; continue
        if c in "\"'`":
            q = c; out.append(c); i += 1; continue
        if c == "#":
            prev = src[i - 1] if i else "\n"
            shebang = i == 0 and src.startswith("#!")
            if not shebang and (not shell or prev in " \t\n;|&("):
                while i < n and src[i] != "\n":
                    i += 1
                continue
        out.append(c); i += 1
    return _squeeze("".join(out).split("\n"))


_HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1")


def strip_shell(src: str) -> str:
    """셸 스크립트. heredoc 본문은 셸 주석 규칙을 적용하지 않는다(파이썬이면 파이썬 규칙, 아니면 그대로)."""
    lines, parts, chunk, i = src.split("\n"), [], [], 0
    while i < len(lines):
        ln = lines[i]
        chunk.append(ln)
        m = _HEREDOC.search(ln) if "<<<" not in ln else None
        i += 1
        if not m:
            continue
        end = next((j for j in range(i, len(lines)) if lines[j].strip() == m.group(2)), None)
        if end is None:
            sys.exit("strip_shell: heredoc 끝을 찾지 못함")
        body = "\n".join(lines[i:end])
        if re.search(r"(?i)\bpy(thon)?\d*\b", ln[: m.start()]):
            body = strip_python(body)
        parts += [strip_hash("\n".join(chunk), shell=True), body, lines[end]]
        chunk, i = [], end + 1
    if chunk:
        parts.append(strip_hash("\n".join(chunk), shell=True))
    return "\n".join(x for x in parts if x)


def strip_comments(src: str, suffix: str) -> str:
    suffix = suffix.lower()
    if suffix == ".py":
        return strip_python(src)
    if suffix in {".r", ".sh"}:
        if suffix == ".sh":
            return strip_shell(src)
        return strip_hash(src, shell=False)
    return src


_BANNER = re.compile(r"^# ─+ (\d+)\. (.*?)\s*─*$")
PART_ROOT = {"embed": "cmd_embed", "finetune": "cmd_adapt"}


def extract_part(src: str, part: str) -> str:
    """fm/<모델>.py 에서 서브커맨드 하나가 실제로 부르는 최상위 정의만 추린다.

    embed    : cmd_embed 가 닿는 정의 중 어댑터 섹션 앞(설정 · 입력 · 전처리 · backbone)에 있는 것 + import
    finetune : cmd_adapt 가 닿는 정의 중 side-adapter · adapt 섹션에 있는 것
    """
    root = PART_ROOT[part]
    lines = src.split("\n")
    secs = [(i + 1, m.group(2).lower()) for i, l in enumerate(lines) if (m := _BANNER.match(l))]
    ft_start = [i for i, t in secs if t.startswith("side-adapter")]
    if not ft_start:
        sys.exit("extract_part: side-adapter 섹션 배너가 없음")

    def sec(lineno: int) -> str:
        cur = ""
        for i, t in secs:
            if i > lineno:
                break
            cur = t
        return cur

    tree = ast.parse(src)
    named: dict[str, ast.AST] = {}
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            named[n.name] = n
        elif isinstance(n, (ast.Assign, ast.AnnAssign)):
            for t in (n.targets if isinstance(n, ast.Assign) else [n.target]):
                for x in ast.walk(t):
                    if isinstance(x, ast.Name):
                        named.setdefault(x.id, n)
    if root not in named:
        sys.exit(f"extract_part: {root} 없음")
    seen, stack = set(), [root]
    while stack:
        nm = stack.pop()
        if nm in seen:
            continue
        seen.add(nm)
        stack += [x.id for x in ast.walk(named[nm]) if isinstance(x, ast.Name) and x.id in named and x.id not in seen]
    keep = {id(named[nm]) for nm in seen}
    out = []
    for n in tree.body:
        t = sec(n.lineno)
        is_ft = t.startswith("side-adapter") or t.startswith("adapt")
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            ok = part == "embed"
        elif id(n) not in keep:
            ok = False
        elif n is named[root]:
            ok = True
        else:
            ok = (n.lineno < ft_start[0]) if part == "embed" else is_ft
        if ok:
            first = min([n.lineno] + [d.lineno for d in getattr(n, "decorator_list", [])])
            out.append("\n".join(lines[first - 1: n.end_lineno]))
    return "\n\n".join(out)


def load_code_pages(d: Path) -> list[dict]:
    ms = []
    for f in sorted(d.glob("*.yaml")):
        m = yaml.safe_load(f.read_text())
        m["key"] = f.stem
        ms.append(m)
    return sorted(ms, key=lambda m: (m.get("order", 99), m["key"]))


def code_page(m: dict) -> tuple[str, int]:
    """코드 페이지 1개. DW 의 파일을 읽어 (필요하면 발췌하고) 주석을 지운 뒤 접힌 블록으로 싣는다."""
    L = [f"# {m['title']}", "", str(m.get("summary", "")), ""]
    if m.get("flow"):
        L += ['<p class="rf-flow">' + "<b>→</b>".join(f"<span>{esc(x)}</span>" for x in m["flow"]) + "</p>", ""]
    if m.get("notes"):
        L += ['!!! note "주의"', ""] + [f"    - {x}" for x in m["notes"]] + [""]
    n = 0
    for st in m.get("steps") or []:
        L += [f"## {st['name']}", ""]
        if st.get("text"):
            L += [str(st["text"]), ""]
        for fg in st.get("figures") or []:  # 그림: 위키 저장소 안 경로가 먼저, 없으면 DW 경로
            fp = next((b / str(fg["path"]) for b in (ROOT, SRC) if (b / str(fg["path"])).is_file()), None)
            pl = place(fp, f"modality_{m['key']}", m.get("n_fig", 0) + 1, "f") if fp else None
            if not pl:
                print(f"  ! {m['key']}: 그림 없음 {fg['path']}", file=sys.stderr)
                continue
            m["n_fig"] = m.get("n_fig", 0) + 1
            L += [fig_html(pl[0], pl[1], str(fg.get("caption", "")), "../", f"modality_{m['key']}", True), ""]
        for c in st.get("code") or []:
            src = SRC / str(c["path"])
            if not src.is_file():
                print(f"  ! {m['key']}: 코드 없음 {c['path']}", file=sys.stderr)
                continue
            body = src.read_text(errors="replace").rstrip("\n")
            total = body.count("\n") + 1
            if c.get("part"):
                body = extract_part(body, c["part"])
            body = strip_comments(body, src.suffix)  # 주석 · docstring 은 빼고 동작하는 코드만 싣는다
            keep = STRIPPED / (str(c["path"]) + (f".{c['part']}" if c.get("part") else ""))
            keep.parent.mkdir(parents=True, exist_ok=True)
            keep.write_text(body + "\n")
            if SECRET.search(body):
                sys.exit(f"{c['path']}: 비밀값처럼 보이는 줄이 있어 중단")
            lines = body.split("\n")
            note = f" — {c['note']}" if c.get("note") else ""
            size = f"{len(lines):,}줄, 원 파일 {total:,}줄에서 발췌" if c.get("part") else f"{len(lines):,}줄"
            title = (f"{c['note']} ({size})" if c.get("part") else f"{src.name}{note} ({size})").replace('"', "'")
            L += [f'??? example "{title}"', "", f"    ````{LANG.get(src.suffix.lower(), 'text')}"]
            L += ["    " + ln.replace("\t", "    ") for ln in lines] + ["    ````", ""]
            n += 1
    return "\n".join(L), n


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
        f"<span>{KINDS[t['kind']]}</span><span>figure {len(t['figures'])}장</span>"
        + (f"<span>표 {len(t['tables'])}개</span>" if t["tables"] else "") + "</p>\n"
    )
    if t.get("question"):
        L += ['!!! question "질문"', f"    {t['question']}", ""]
    if t.get("conclusion"):
        L += ['!!! success "결론"', f"    {t['conclusion']}", ""]
    if t.get("setup"):
        L += ["## 어떻게 쟀나", ""] + [f"- {x}" for x in t["setup"]] + [""]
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
    if t["tables"]:
        L += ["## 결과 표", ""]
        for i, tb in enumerate(t["tables"], 1):
            L += [f"**표 {i}.** {tb['caption']}", ""]
            L.append("| " + " | ".join(md_cell(h) for h in tb["header"]) + " |")
            L.append("|" + "---|" * len(tb["header"]))
            L += ["| " + " | ".join(md_cell(c) for c in r) + " |" for r in tb["rows"]]
            note = f" · 전체 {tb['total']}행 중 {len(tb['rows'])}행" if tb["total"] > len(tb["rows"]) else ""
            src = f" ← <code>{esc(tb['source'])}</code>" if tb["source"] else ""
            L += ["", f'<p class="rf-src">원본: <code>{esc(tb["rel"])}</code>{src}{note}</p>', ""]
    if t.get("variants"):
        L += ["## 변형 · 후속 테스트", "", "제목을 누르면 그림이 펼쳐집니다.", ""]
        for v in t["variants"]:
            title = f"{v['name']} — {v.get('result', '')}".replace('"', "'")
            L += [f'??? note "{title}"', ""]
            if v.get("placed"):
                L += ["    " + fig_html(v["placed"][0], v["placed"][1], v["name"], up, t["id"] + "-var", True), ""]
            else:
                L += ["    그림 없음", ""]
    if t.get("code_page"):
        L += ["## 코드", "", f"[이 테스트에 쓴 코드 보기]({t['code_page']}.md)", ""]
    s = t["sources"]
    rows = [(k, s.get(v)) for k, v in [("문서", "doc"), ("결과 디렉토리", "report_dir"), ("코드", "code"), ("WORKLOG 항목", "worklog")] if s.get(v)]
    if rows:
        L += ["## 출처", "", "| 종류 | 위치 (DW 기준) |", "|---|---|"]
        L += [f"| {k} | `{md_cell(v)}` |" for k, v in rows]
        L.append("")
    return "\n".join(L)


def card(t: dict, up: str, here_theme: str | None = None) -> str:
    href = (f"{t['id']}.html" if here_theme == t["theme"] else f"{up}themes/{t['theme']}/{t['id']}.html")
    thumb = f'<img src="{up}{esc(t["placed"][0][1][1])}" alt="" class="rf-noglb" loading="lazy">' if t["placed"] else f'<span class="rf-noimg">{"표 " + str(len(t["tables"])) + "개" if t["tables"] else "figure 없음"}</span>'
    first = t["results"][0] if t["results"] else (t.get("question") or "")
    tags = "".join(f"<i>{esc(x)}</i>" for x in t["tags"][:5])
    return (
        f'<a class="rf-card" href="{href}"><span class="rf-card-img">{thumb}</span><span class="rf-card-body">'
        f'<span class="rf-card-date">{esc(t["date"])} · {esc(THEMES[t["theme"]][0])} · figure {len(t["figures"])}{" · 표 " + str(len(t["tables"])) if t["tables"] else ""}</span>'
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
        for v in t.get("variants") or []:
            vp = SRC / str(v.get("figure", ""))
            v["placed"] = place(vp, t["id"], len(t["placed"]) + 1 + (t.get("variants") or []).index(v), "v") if v.get("figure") and vp.is_file() else None
            if v.get("figure") and not v["placed"]:
                print(f"  ! {t['id']}: 변형 figure 없음 {v['figure']}", file=sys.stderr)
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

    code_pages: dict[str, list[dict]] = {}
    n_code = 0
    for key, (name, desc) in THEMES.items():
        ts = by_theme.get(key, [])
        d = DOCS / "themes" / key
        d.mkdir(parents=True, exist_ok=True)
        cps = code_pages[key] = load_code_pages(PAGES / key)
        L = [f"# {name}", "", desc, ""]
        if cps:
            L += ["## 코드", "", '<div class="rf-themes">']
            for m in cps:
                text, n = code_page(m)
                n_code += n
                (d / f"{m['key']}.md").write_text(text)
                L.append(f'<a class="rf-theme" href="{m["key"]}.html"><strong>{esc(m["title"])}</strong><span>{esc(m.get("summary", ""))}</span><em>코드 {n}개</em></a>')
            L += ["</div>", ""]
        if ts:
            L += ["## 결과 요약", "", "최신순. ★ = 지금 유효한 결론.", "", "| 날짜 | 테스트 | 한 줄 결론 |", "|---|---|---|"]
            for t in ts:
                first = t.get("conclusion") or (t["results"][0] if t["results"] else "")
                star = "★ " if t.get("current") else ""
                L.append(f"| {t['updated'] or t['date']} | {star}[{md_cell(t.get('short') or t['title'])}]({t['id']}.md) | {md_cell(first)} |")
            L.append("")
        elif not cps:
            L += ["아직 항목이 없습니다.", ""]
        (d / "index.md").write_text("\n".join(L))

    # 모달리티 (전처리 코드)
    mods = load_code_pages(MODALITY)
    (DOCS / "modality").mkdir(parents=True, exist_ok=True)
    n_mod = 0
    cards = []
    for m in mods:
        text, n = code_page(m)
        n_mod += n
        (DOCS / "modality" / f"{m['key']}.md").write_text(text)
        cards.append(f'<a class="rf-theme" href="{m["key"]}.html"><strong>{esc(m["title"])}</strong><span>{esc(m.get("summary", ""))}</span><em>{f"코드 {n}개" if n or not m.get("n_fig") else f"그림 {m['n_fig']}장"}</em></a>')
    (DOCS / "modality" / "index.md").write_text("\n".join(
        [f"# {MODALITY_NAME}", "", MODALITY_DESC + ". 코드는 접혀 있고, 파일 이름을 누르면 펼쳐집니다.", "", '<div class="rf-themes">'] + cards + ["</div>", ""]))

    # 글 탭 (논문 작업 · 참고 문헌): notes/<key>/*.md 를 그대로 복사. 목차 순서는 index.md 안의 링크 순서, 나머지는 파일 이름순.
    note_pages: dict[str, list[tuple[str, str]]] = {}
    for key in NOTE_SECTIONS:
        src = NOTES / key
        if not (src / "index.md").is_file():
            sys.exit(f"notes/{key}/index.md 가 없습니다")
        shutil.copytree(src, DOCS / key)
        files = sorted(f.name for f in src.glob("*.md") if f.name != "index.md")
        linked = [x for x in re.findall(r"\]\(([\w\-]+\.md)\)", (src / "index.md").read_text()) if x in files]
        order = list(dict.fromkeys(linked)) + [f for f in files if f not in linked]
        note_pages[key] = []
        for f in order:
            h = re.search(r"^# +(.+)$", (src / f).read_text(), re.M)
            note_pages[key].append((h.group(1).strip() if h else f[:-3], f))

    # 홈
    L = ["---", "hide:", "  - toc", "  - navigation", "---", "", "# scFM 예후 연구 — 작업·결과 기록", "",
         "연구하면서 한 작업과 결과물을 모아 두고 나중에 다시 찾아보는 곳입니다.", ""]
    if tasks:
        L += [f"작업 **{len(tasks)}건** · 대표 figure **{n_fig}장** · 결과 표 **{sum(len(t['tables']) for t in tasks)}개**", ""]
    L += ['<div class="rf-themes">']
    for key, (name, desc) in THEMES.items():
        ts = by_theme.get(key, [])
        L.append(f'<a class="rf-theme" href="themes/{key}/index.html"><strong>{esc(name)}</strong><span>{esc(desc)}</span><em>코드 페이지 {len(code_pages[key])}개 · 작업 {len(ts)}건</em></a>')
    L.append(f'<a class="rf-theme" href="modality/index.html"><strong>{esc(MODALITY_NAME)}</strong><span>{esc(MODALITY_DESC)}</span><em>코드 {n_mod}개</em></a>')
    for key, (name, desc) in NOTE_SECTIONS.items():
        L.append(f'<a class="rf-theme" href="{key}/index.html"><strong>{esc(name)}</strong><span>{esc(desc)}</span><em>페이지 {len(note_pages[key])}개</em></a>')
    L += ["</div>", ""]
    (DOCS / "index.md").write_text("\n".join(L))

    # 큰 목차는 주제 3개 + 모달리티 (타임라인 · 갤러리 · 태그 페이지는 만들지 않는다). 홈은 사이트 제목을 누르면 간다.
    nav = []
    for key, (name, _) in THEMES.items():
        items = [f"themes/{key}/index.md"] + [{m["title"]: f"themes/{key}/{m['key']}.md"} for m in code_pages[key]]
        items += [{f"{t['date'][5:]} {t.get('short') or t['title']}": f"themes/{key}/{t['id']}.md"} for t in by_theme.get(key, [])]
        nav.append({name: items})
    nav.append({MODALITY_NAME: ["modality/index.md"] + [{m["title"]: f"modality/{m['key']}.md"} for m in mods]})
    for key, (name, _) in NOTE_SECTIONS.items():
        nav.append({name: [f"{key}/index.md"] + [{title: f"{key}/{f}"} for title, f in note_pages[key]]})
    cfg = yaml.safe_load((ROOT / "theme" / "mkdocs.base.yml").read_text())
    cfg["nav"] = nav
    (ROOT / "mkdocs.yml").write_text(
        "# build_site.py 가 theme/mkdocs.base.yml + catalog 로 생성. 직접 고치지 말 것.\n"
        + yaml.safe_dump(cfg, allow_unicode=True, sort_keys=False, width=200)
    )
    size = sum(p.stat().st_size for p in (DOCS / "assets").rglob("*") if p.is_file()) / 1e6 if (DOCS / "assets").exists() else 0
    print(f"작업 {len(tasks)}건, 대표 figure {n_fig}장, 결과 표 {sum(len(t['tables']) for t in tasks)}개, 갤러리 figure {sum(len(t['more_placed']) for t in tasks)}장, 이미지 {size:.0f} MB")


if __name__ == "__main__":
    main()
