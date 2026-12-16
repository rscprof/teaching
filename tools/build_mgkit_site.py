#!/usr/bin/env python3
"""Build the УКИТ materials browser inside the teaching repo.

Default mode (local): syncs vetted files from
~/nextcloud/files/organized_hand/МГКИТ/published into <repo>/mgkit/
(skipping anything that mentions student names), keeps CI-generated PDFs,
then regenerates index.html in every directory.

--index-only: regenerate index pages from the current mgkit/ tree without
copying (used by GitHub Actions after tex -> pdf compilation).

Index rules: only compiled output is published - PDFs replace .tex and
.docx sources, which are never listed. Build helpers (.cls/.sh/.py), images,
intermediate artifacts, dotfiles and \\input fragments are hidden.

Run:  python3 tools/build_mgkit_site.py [--index-only]
"""
import os, re, shutil, sys
from urllib.parse import quote

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser("~/nextcloud/files/organized_hand/МГКИТ/published")
DST = os.path.join(REPO, "mgkit")
MANIFEST = os.path.join(DST, ".build_manifest")

# --- files/dirs excluded from publication (student surnames & personal data) ---
EXCLUDE_DIRS = {
    "ПП-СР1-2014_2015",          # student coursework, surnames in filenames/content
}
EXCLUDE_FILES = {
    os.path.join("ОП", "2013", "for_parents.tex"),   # student full name + grades
    os.path.join("ОП", "2014", "parents.txt"),       # student surnames + comments
}

# extensions never listed on the pages (build helpers and Office sources —
# .docx/.doc are published as compiled PDFs by the CI, see compile_docx.py)
HIDDEN_EXT = {'.cls', '.sh', '.py', '.docx', '.doc'}
# images and TeX intermediate artifacts are assets, not downloadable documents
IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.gif', '.svg', '.bmp', '.webp', '.ico'}
ARTIFACT_EXT = {'.xdv', '.aux', '.log', '.out', '.toc', '.lof', '.lot',
                '.fls', '.fdb_latexmk', '.ps', '.dvi', '.gz', '.bbl', '.blg',
                '.idx', '.ilg', '.ind'}

COURSE_TITLES = {
    "ОП":        ("Основы программирования", "лекции, экзаменационные билеты, задачи, рабочие программы"),
    "ОС":        ("Операционные системы", "практические работы, контрольные, экзаменационные билеты"),
    "ОСиС":      ("ОСиС", "экзаменационные билеты и практика (специальность 09.02.07)"),
    "СП":        ("Прикладное и системное программирование", "теория, практика, ассемблер, билеты (вкл. 2021)"),
    "РМП":       ("Разработка мобильных приложений", "конспекты: архитектурные подходы, Gradle, Media, WorkManager"),
    "Квал":      ("Квалификационные экзамены", "шаблон и текст экзаменационных билетов"),
    "ЭОР":       ("Электронные образовательные ресурсы", "лекции, задачи и практики по курсам ОП, СП, РМП, МДК.05.02"),
    "about_pks": ("О специальностях", "презентации о специальностях ПКС (09.02.03) и ИСП (09.02.07)"),
}

# descriptive display names for nested folders (raw dir names are cryptic)
DIR_LABELS = {
    "ОП/2012": ("2012 год", "лекции, контрольные работы, экзаменационные билеты"),
    "ОП/2013": ("2013 год", "лекции, контрольные работы, задачи, МКР, экзаменационные билеты"),
    "ОП/2014": ("2014 год", "экзаменационные билеты, материалы экзамена, МКР"),
    "ОП/2015": ("2015 год", "письменные опросы (группа П-203)"),
    "ОП/2019": ("2019 год", "опросники, контрольная работа, письменные опросы"),
    "ОП/2022": ("2022 год", "сборник практических работ для ИСП (09.02.07)"),
    "ОП/2023": ("2023 год", "сборник практических работ для ИСП (09.02.07)"),
    "ОП/bilets": ("Программы к экзаменационным билетам", "трассировки на Паскале: массивы, списки, указатели"),
    "ОС/bilets": ("Билеты и вопросы к экзамену", "вопросы, практика, теория, шаблон билета"),
    "ОСиС/bilets": ("Билеты и вопросы к экзамену", "набор вопросов 208, практика, шаблоны"),
    "ОСиС/bilets_206": ("Билеты и вопросы к экзамену (206)", "наборы вопросов 206 и 208, практика, шаблоны"),
    "СП/2021 bilets": ("Билеты 2021 года", "экзаменационные билеты (304, 305), вопросы, практика, шаблоны"),
    "ЭОР/ОП": ("Основы программирования", "лекции 13, 18, 20–22; задачи 10–15"),
    "ЭОР/СП": ("Прикладное и системное программирование", "задачи 1–6, темы, независимые работы, Flat Assembler"),
    "ЭОР/РМП": ("Разработка мобильных приложений", "задачи 1–16"),
    "ЭОР/МДК.05.02": ("МДК.05.02", "лабораторные (UML-диаграммы, генерация кода), практические, задачи"),
}


def dir_label(rel):
    """(name, desc) display label for a directory rel, or None."""
    rel = rel.replace(os.sep, "/")
    return DIR_LABELS.get(rel) or COURSE_TITLES.get(rel)

PAGE_TMPL = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<style>
:root {{ color-scheme: light dark }}
body {{ font-family: system-ui, -apple-system, "Segoe UI", Roboto, Arial; margin: 32px auto; max-width: 860px; padding: 0 16px; background: #fff; color: #111 }}
@media (prefers-color-scheme: dark) {{ body {{ background: #0b0b0b; color: #ddd }} }}
h1 {{ font-size: 1.3rem }}
.crumbs {{ font-size: .85rem; opacity: .7; margin-bottom: 14px }}
.crumbs a {{ color: inherit }}
ul {{ list-style: none; padding: 0 }}
li {{ margin: .35rem 0 }}
a {{ color: inherit; text-decoration: none; border-bottom: 1px solid rgba(128,128,128,.35) }}
a:hover {{ border-bottom-color: currentColor }}
.dir {{ font-weight: 600 }}
.size {{ font-size: .8rem; opacity: .6; margin-left: .5em }}
.src {{ font-size: .75rem; opacity: .55; margin-left: .6em }}
footer {{ margin-top: 28px; font-size: .8rem; opacity: .55 }}
</style>
</head>
<body>
<nav class="crumbs">{crumbs}</nav>
<h1>{title}</h1>
<ul>
{items}
</ul>
<footer>Материалы курсов УКИТ (МГУТУ им. К.Г. Разумовского).</footer>
</body>
</html>
"""


def excluded(rel):
    parts = rel.split(os.sep)
    if parts[0] in EXCLUDE_DIRS:
        return True
    if rel in EXCLUDE_FILES:
        return True
    # .cpt are bare "\input{...}" stubs (ticket assembly helpers) - never published
    if os.path.splitext(rel)[1].lower() == '.cpt':
        return True
    # _-prefixed files/dirs are stripped by Jekyll on GitHub Pages (404 there);
    # they are legacy drafts (_p/_q1/_q2.txt duplicates), never published
    return any(p.startswith('_') for p in parts)


def visible_file(d, fn):
    """Whether a file in directory d should be listed."""
    if fn.startswith('.') or fn.startswith('_') or fn == 'index.html':
        return False
    if fn.startswith('template'):
        return False  # internal stubs (template.tex / template_common.pdf)
    ext = os.path.splitext(fn)[1].lower()
    if ext in HIDDEN_EXT or ext in IMAGE_EXT or ext in ARTIFACT_EXT:
        return False
    if ext == '.tex':
        # sources are never published directly - only their compiled PDFs
        return False
    return True


def _balanced_brace(text, open_idx):
    """open_idx points at '{'; return the balanced inner content or None."""
    depth = 0
    start = None
    i = open_idx
    n = len(text)
    while i < n:
        c = text[i]
        if c == '\\':
            i += 2
            continue
        if c == '{':
            depth += 1
            if depth == 1:
                start = i + 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return text[start:i]
        i += 1
    return None


def _clean_title(t):
    t = re.sub(r'\\{2,}', ' ', t)            # \\ / \\\\ line breaks -> space
    t = re.sub(r'\\[a-zA-Z@]+\*?', ' ', t)   # \command -> space
    t = re.sub(r'\\([^a-zA-Z])', r'\1', t)   # \& \$ \_ -> bare character
    t = t.replace('{', '').replace('}', '')
    return re.sub(r'\s+', ' ', t).strip()


def extract_title(path):
    """Meaningful document name from \\title or \\setDiscipline, or None."""
    try:
        with open(path, encoding='utf-8', errors='replace') as fh:
            text = fh.read()
    except OSError:
        return None
    for pat in (r'\\title\s*(?:\[[^\]]*\])?\s*\{', r'\\setDiscipline\s*\{'):
        m = re.search(pat, text)
        if m:
            inner = _balanced_brace(text, m.end() - 1)
            if inner:
                cleaned = _clean_title(inner)
                if cleaned:
                    return cleaned
    return None


def year_of(name):
    """Last 20xx year appearing in a file/dir name, else None."""
    m = re.findall(r'20\d{2}', name)
    return int(m[-1]) if m else None


def base_label(root, fn):
    """Human-friendly link text: document title (+ year) or cleaned name."""
    base, ext = os.path.splitext(fn)
    if ext.lower() in ('.tex', '.pdf'):
        tex_path = os.path.join(root, base + '.tex')
        if os.path.exists(tex_path):
            title = extract_title(tex_path)
            if title:
                y = year_of(base)
                if y and str(y) not in title:
                    return f"{title} ({y})"
                return title
    return base.replace('_', ' ')


def _sort_key(name):
    """Newest-first: dated items by year desc, then undated by name."""
    y = year_of(name)
    return (0 if y else 1, -(y or 0), name.lower())


def human_size(n):
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024 or unit == "ГБ":
            return f"{n:.0f} {unit}" if unit == "Б" else f"{n:.0f} {unit}"
        n /= 1024.0


def file_sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def transcode_utf8(path):
    """Rewrite legacy 8-bit text files (cp1251/cp866/koi8-r) as UTF-8: browsers
    default to UTF-8, so cp1251 sources render as mojibake otherwise."""
    try:
        data = open(path, 'rb').read()
    except OSError:
        return
    try:
        data.decode('utf-8')
        return  # already utf-8
    except UnicodeDecodeError:
        pass
    for enc in ('cp1251', 'cp866', 'koi8-r', 'iso8859-5'):
        try:
            text = data.decode(enc)
        except UnicodeDecodeError:
            continue
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        print(f'  transcoded to utf-8: {os.path.relpath(path, DST)} (was {enc})')
        return


def sync():
    """Copy vetted sources from Nextcloud, keeping generated PDFs/indexes."""
    if not os.path.isdir(SRC):
        sys.exit(f"source not found: {SRC}")
    src_files = {}
    for root, dirs, files in os.walk(SRC):
        dirs.sort()
        rel_root = os.path.relpath(root, SRC)
        dirs[:] = [d for d in dirs if not excluded(
            d if rel_root == "." else os.path.join(rel_root, d))]
        for fn in files:
            rel = fn if rel_root == "." else os.path.join(rel_root, fn)
            if not excluded(rel):
                src_files[rel] = file_sha(os.path.join(SRC, rel))
    old = {}
    if os.path.exists(MANIFEST):
        for line in open(MANIFEST, encoding='utf-8').read().splitlines():
            if line.strip():
                sha_, _, rel = line.partition('  ')
                old[rel] = sha_
    os.makedirs(DST, exist_ok=True)
    copied = removed = 0
    for rel in sorted(src_files):
        d = os.path.dirname(os.path.join(DST, rel))
        os.makedirs(d, exist_ok=True)
        dst_p = os.path.join(DST, rel)
        if not os.path.exists(dst_p):
            copied += 1
        shutil.copy2(os.path.join(SRC, rel), dst_p)
        if rel.lower().endswith(('.txt', '.pas')):
            transcode_utf8(dst_p)
        # tex content changed -> drop stale CI-generated PDF so it recompiles
        if (rel.endswith('.tex') and old.get(rel) != src_files[rel]):
            gen_pdf = dst_p[:-4] + '.pdf'
            if rel[:-4] + '.pdf' not in src_files and os.path.exists(gen_pdf):
                os.remove(gen_pdf)
    for rel in sorted(set(old) - set(src_files)):
        p = os.path.join(DST, rel)
        if os.path.exists(p):
            os.remove(p)
            removed += 1
            if rel.endswith('.tex'):
                gen_pdf = os.path.join(DST, rel[:-4] + '.pdf')
                if rel[:-4] + '.pdf' not in src_files and os.path.exists(gen_pdf):
                    os.remove(gen_pdf)
                    removed += 1
            d = os.path.dirname(p)
            while d != DST and not os.listdir(d):
                os.rmdir(d)
                d = os.path.dirname(d)
    with open(MANIFEST, 'w', encoding='utf-8') as f:
        for rel in sorted(src_files):
            f.write(f"{src_files[rel]}  {rel}\n")
    print(f"synced {len(src_files)} files from source (new: {copied}, stale removed: {removed})")


def write_indexes():
    # bottom-up: does a directory hold anything worth linking to?
    _hc = {}

    def has_content(d):
        if d in _hc:
            return _hc[d]
        _hc[d] = False
        try:
            entries = os.listdir(d)
        except OSError:
            return False
        res = False
        for e in entries:
            p = os.path.join(d, e)
            if os.path.isdir(p):
                if not e.startswith('.') and has_content(p):
                    res = True
                    break
            elif visible_file(d, e):
                res = True
                break
        _hc[d] = res
        return res

    n = 0
    pruned = 0
    for root, dirs, files in os.walk(DST):
        dirs.sort()
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        rel = os.path.relpath(root, DST)
        # a directory with nothing visible to list is not part of the site
        if rel != "." and not has_content(root):
            stale = os.path.join(root, "index.html")
            if os.path.exists(stale):
                os.remove(stale)
                pruned += 1
            continue
        parts = [] if rel == "." else rel.split(os.sep)
        depth = len(parts)
        up = "../" * depth
        crumbs = []
        if depth:
            crumbs.append(f'<a href="{up}index.html">УКИТ</a>')
            for i, part in enumerate(parts):
                lab = dir_label(os.sep.join(parts[:i + 1]))
                label = lab[0] if lab else part
                if i == depth - 1:
                    crumbs.append(label)  # current page: plain text, not a self-link
                else:
                    # climbing depth-i-1 levels from the page dir already lands on
                    # this crumb's own directory; appending the part name doubled
                    # the segment (ОП/ОП/index.html -> 404)
                    href = "../" * (depth - i - 1) + "index.html"
                    crumbs.append(f'<a href="{href}">{label}</a>')
        items = []
        for d in sorted(dirs, key=_sort_key):
            if not has_content(os.path.join(root, d)):
                continue
            lab = dir_label(os.path.join(rel, d) if rel != "." else d)
            if lab:
                name, desc = lab
                items.append(f'<li><a class="dir" href="{quote(d)}/index.html">📁 {name}</a>'
                             f'<span class="size">{desc}</span></li>')
            else:
                items.append(f'<li><a class="dir" href="{quote(d)}/index.html">📁 {d}/</a></li>')
        vis = sorted((f for f in files if visible_file(root, f)), key=_sort_key)
        labels = {f: base_label(root, f) for f in vis}
        counts = {}
        for f in vis:
            counts[labels[f]] = counts.get(labels[f], 0) + 1
        for f in vis:
            lab = labels[f]
            if counts[lab] > 1:  # same title twice -> append a distinguishing token
                stem, ext = os.path.splitext(f)
                nums = re.findall(r'\d+', stem)
                if nums:
                    lab = f"{lab} {nums[-1]}"
                else:
                    lab = f"{lab} ({ext.lstrip('.')})"
            size = human_size(os.path.getsize(os.path.join(root, f)))
            items.append(f'<li><a href="{quote(f)}">{lab}</a>'
                         f'<span class="size">{size}</span></li>')
        if rel == ".":
            title = "УКИТ — материалы курсов"
        else:
            lab = dir_label(rel)
            title = lab[0] if lab else rel.replace(os.sep, " / ")
        html = PAGE_TMPL.format(title=title, crumbs=" → ".join(crumbs), items="\n".join(items))
        with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(html)
        n += 1
    print(f"generated {n} index pages, pruned {pruned} empty dirs -> {DST}")


def main():
    index_only = "--index-only" in sys.argv
    if not index_only:
        sync()
    write_indexes()


if __name__ == "__main__":
    main()