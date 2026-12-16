#!/usr/bin/env python3
"""Build the УКИТ materials browser inside the teaching repo.

Default mode (local): syncs vetted files from
~/nextcloud/files/organized_hand/МГКИТ/published into <repo>/mgkit/
(skipping anything that mentions student names), keeps CI-generated PDFs,
then regenerates index.html in every directory.

--index-only: regenerate index pages from the current mgkit/ tree without
copying (used by GitHub Actions after tex -> pdf compilation).

Index rules: PDFs are published instead of .tex sources; .tex is shown only
as a fallback when no compiled PDF exists. Build helpers (.cls/.sh/.py),
dotfiles and \\input fragments are hidden.

Run:  python3 tools/build_mgkit_site.py [--index-only]
"""
import os, shutil, sys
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

# extensions never listed on the pages (compilation helpers)
HIDDEN_EXT = {'.cls', '.sh', '.py'}

COURSE_TITLES = {
    "ОП":        ("Основы программирования", "лекции, экзаменационные билеты, задачи, рабочие программы"),
    "ОС":        ("Операционные системы", "практические работы, контрольные, экзаменационные билеты"),
    "ОСиС":      ("ОСиС", "экзаменационные билеты и практика (специальность 09.02.05)"),
    "СП":        ("Прикладное и системное программирование", "теория, практика, ассемблер, билеты (вкл. 2021)"),
    "РМП":       ("Разработка мобильных приложений", "конспекты: архитектурные подходы, Gradle, Media, WorkManager"),
    "Квал":      ("Квалификационные экзамены", "шаблон и текст экзаменационных билетов"),
    "ЭОР":       ("Электронные образовательные ресурсы", "лекции, задачи и практики по курсам ОП, СП, РМП, МДК.05.02"),
    "about_pks": ("О специальностях", "презентации о специальностях ПКС (09.02.03) и ИСП (09.02.05)"),
}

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
    return rel in EXCLUDE_FILES


def is_complete_doc(path):
    """True if the .tex is a standalone document (has \\documentclass)."""
    try:
        with open(path, encoding='utf-8', errors='replace') as f:
            return '\\documentclass' in f.read(4096)
    except OSError:
        return False


def visible_file(d, fn):
    """Whether a file in directory d should be listed."""
    if fn.startswith('.') or fn == 'index.html':
        return False
    ext = os.path.splitext(fn)[1].lower()
    if ext in HIDDEN_EXT:
        return False
    if ext == '.tex':
        # published as PDF instead; show source only as fallback
        if os.path.exists(os.path.join(d, fn[:-4] + '.pdf')):
            return False
        return is_complete_doc(os.path.join(d, fn))
    return True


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
    n = 0
    for root, dirs, files in os.walk(DST):
        dirs.sort()
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        rel = os.path.relpath(root, DST)
        parts = [] if rel == "." else rel.split(os.sep)
        depth = len(parts)
        up = "../" * depth
        crumbs = []
        if depth:
            crumbs.append(f'<a href="{up}index.html">УКИТ</a>')
            for i, part in enumerate(parts):
                href = "../" * (depth - i - 1) + quote(part) + "/index.html"
                crumbs.append(f'<a href="{href}">{part}</a>')
        items = []
        for d in dirs:
            if rel == "." and d in COURSE_TITLES:
                name, desc = COURSE_TITLES[d]
                items.append(f'<li><a class="dir" href="{quote(d)}/index.html">📁 {name}</a>'
                             f'<span class="size">{desc}</span></li>')
            else:
                items.append(f'<li><a class="dir" href="{quote(d)}/index.html">📁 {d}/</a></li>')
        for f in sorted(files):
            if not visible_file(root, f):
                continue
            size = human_size(os.path.getsize(os.path.join(root, f)))
            note = '<span class="src">источник (не скомпилировано)</span>' \
                if f.endswith('.tex') else ''
            items.append(f'<li><a href="{quote(f)}">{f}</a>'
                         f'<span class="size">{size}</span>{note}</li>')
        if not items:
            items.append("<li>— пусто —</li>")
        title = "УКИТ — материалы курсов" if rel == "." else rel.replace(os.sep, " / ")
        html = PAGE_TMPL.format(title=title, crumbs=" → ".join(crumbs), items="\n".join(items))
        with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(html)
        n += 1
    print(f"generated {n} index pages -> {DST}")


def main():
    index_only = "--index-only" in sys.argv
    if not index_only:
        sync()
    write_indexes()


if __name__ == "__main__":
    main()