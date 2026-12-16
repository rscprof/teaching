#!/usr/bin/env python3
"""Build the МГКИТ materials browser inside the teaching repo.

Copies vetted files from ~/nextcloud/files/organized_hand/МГКИТ/published
into <repo>/mgkit/, skipping anything that mentions student names, and
generates a browsable index.html in every directory.

Run:  python3 tools/build_mgkit_site.py
"""
import os, re, shutil, sys
from urllib.parse import quote

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.expanduser("~/nextcloud/files/organized_hand/МГКИТ/published")
DST = os.path.join(REPO, "mgkit")

# --- files/dirs excluded from publication (student surnames & personal data) ---
EXCLUDE_DIRS = {
    "ПП-СР1-2014_2015",          # student coursework, surnames in filenames/content
}
EXCLUDE_FILES = {
    os.path.join("ОП", "2013", "for_parents.tex"),   # student full name + grades
    os.path.join("ОП", "2014", "parents.txt"),       # student surnames + comments
}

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
footer {{ margin-top: 28px; font-size: .8rem; opacity: .55 }}
</style>
</head>
<body>
<nav class="crumbs">{crumbs}</nav>
<h1>{title}</h1>
<ul>
{items}
</ul>
<footer>Материалы курсов МГКИТ (МГУТУ им. К.Г. Разумовского). Файлы, упоминающие фамилии студентов, не публикуются.</footer>
</body>
</html>
"""


def excluded(rel):
    parts = rel.split(os.sep)
    if parts[0] in EXCLUDE_DIRS:
        return True
    return rel in EXCLUDE_FILES


def human_size(n):
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if n < 1024 or unit == "ГБ":
            return f"{n:.0f} {unit}" if unit == "Б" else f"{n/1:.0f} {unit}"
        n /= 1024.0


def copy_tree():
    if os.path.isdir(DST):
        shutil.rmtree(DST)
    count = 0
    for root, dirs, files in os.walk(SRC):
        dirs.sort()
        rel_root = os.path.relpath(root, SRC)
        # prune excluded dirs
        dirs[:] = [d for d in dirs if not excluded(
            d if rel_root == "." else os.path.join(rel_root, d))]
        out_root = os.path.join(DST) if rel_root == "." else os.path.join(DST, rel_root)
        os.makedirs(out_root, exist_ok=True)
        for fn in sorted(files):
            rel = fn if rel_root == "." else os.path.join(rel_root, fn)
            if excluded(rel):
                continue
            shutil.copy2(os.path.join(root, fn), os.path.join(out_root, fn))
            count += 1
    return count


def write_indexes():
    n = 0
    for root, dirs, files in os.walk(DST):
        dirs.sort()
        rel = os.path.relpath(root, DST)
        # breadcrumbs
        parts = [] if rel == "." else rel.split(os.sep)
        depth = len(parts)
        up = "../" * depth
        crumbs = []
        if depth:
            crumbs.append(f'<a href="{up}index.html">МГКИТ</a>')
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
            if f == "index.html":
                continue
            size = human_size(os.path.getsize(os.path.join(root, f)))
            items.append(f'<li><a href="{quote(f)}">{f}</a><span class="size">{size}</span></li>')
        if not items:
            items.append("<li>— пусто —</li>")
        title = "МГКИТ — материалы курсов" if rel == "." else rel.replace(os.sep, " / ")
        html = PAGE_TMPL.format(title=title, crumbs=" → ".join(crumbs), items="\n".join(items))
        with open(os.path.join(root, "index.html"), "w", encoding="utf-8") as fh:
            fh.write(html)
        n += 1
    return n


def main():
    if not os.path.isdir(SRC):
        sys.exit(f"source not found: {SRC}")
    n = copy_tree()
    m = write_indexes()
    print(f"copied {n} files, generated {m} index pages -> {DST}")


if __name__ == "__main__":
    main()