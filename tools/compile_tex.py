#!/usr/bin/env python3
"""Compile .tex sources inside mgkit/ to PDF (used by GitHub Actions).

Rules:
  - skip fragments (no \\documentclass) — they are \\input includes;
  - skip files that already have a .pdf twin (original published material);
  - engine: XeLaTeX for fontspec/polyglossia/xltxtra docs, pdflatex+dvips
    for pstricks docs, plain pdflatex otherwise;
  - SOURCE_DATE_EPOCH is pinned so rebuilds are byte-identical (no git churn);
  - failures are logged but never abort the run — the index falls back to
    showing the .tex source for files that failed.

Run:  python3 tools/compile_tex.py [dir]
"""
import os, re, shutil, subprocess, sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "mgkit")

SOURCE_DATE_EPOCH = "1735689600"  # 2025-01-01T00:00:00Z — pinned for reproducibility
TIMEOUT = 240

# careful: do not remove original .txt content files
AUX_EXT = ('.aux', '.log', '.out', '.toc', '.fls', '.fdb_latexmk',
           '.synctex.gz', '.ps', '.dvi', '.bbl', '.blg', '.vrb', '.nav',
           '.snm', '.lol', '.lox', '.lot', '.lof')


def pick_engine(dirpath, text):
    # local .cls / template fragments may pull in fontspec/xltxtra etc.
    # (e.g. bilets.cls \documentclass{bilets} -> requires XeTeX)
    aux = text
    try:
        for a in sorted(os.listdir(dirpath)):
            if a.endswith('.cls') or (a.startswith('template') and a.endswith('.tex')):
                try:
                    with open(os.path.join(dirpath, a), encoding='utf-8', errors='replace') as af:
                        aux += af.read()
                except OSError:
                    pass
    except OSError:
        pass
    if re.search(r'fontspec|polyglossia|xltxtra|unicode-math|RequireXeTeX', aux):
        return 'xelatex'
    if re.search(r'\\usepackage(\[.*\])?\{pstricks|\\usepackage(\[.*\])?\{pst-', aux):
        return 'ps'
    return 'pdf'


def latexmk_cmd(engine, tex):
    base = ['latexmk', '-interaction=nonstopmode', tex]
    if engine == 'xelatex':
        return ['latexmk', '-xelatex', '-interaction=nonstopmode', tex]
    if engine == 'ps':
        return ['latexmk', '-ps', '-interaction=nonstopmode', tex]
    return ['latexmk', '-pdf', '-interaction=nonstopmode', tex]


def clean_aux(d):
    for f in os.listdir(d):
        p = os.path.join(d, f)
        if os.path.isfile(p) and any(f.endswith(e) for e in AUX_EXT):
            os.remove(p)


def has_documentclass(text):
    """True only if an *uncommented* \\documentclass appears. A TeX comment runs
    from an unescaped % to end of line; e.g. '% \\documentclass{article}' is a
    fragment, not a document."""
    for line in text.splitlines():
        code = re.split(r'(?<!\\)%', line, maxsplit=1)[0]
        if '\\documentclass' in code:
            return True
    return False


def main():
    ok, skipped, failed = [], [], []
    for dirpath, dirs, files in os.walk(TARGET):
        dirs.sort()
        basenames = set(files)
        for fn in sorted(files):
            if not fn.endswith('.tex'):
                continue
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, TARGET)
            pdf = os.path.join(dirpath, fn[:-4] + '.pdf')
            if os.path.exists(pdf):
                skipped.append(rel)
                continue
            text = open(src, encoding='utf-8', errors='replace').read()
            if not has_documentclass(text):
                skipped.append(rel + ' (fragment)')
                continue
            engine = pick_engine(dirpath, text)
            env = dict(os.environ, SOURCE_DATE_EPOCH=SOURCE_DATE_EPOCH,
                       max_print_line='200')
            sty = os.path.join(REPO, 'tools', 'sty')
            env['TEXINPUTS'] = sty + os.pathsep + env.get('TEXINPUTS', '')
            try:
                r = subprocess.run(latexmk_cmd(engine, fn), cwd=dirpath,
                                   env=env, capture_output=True, timeout=TIMEOUT)
                if engine == 'ps':
                    ps = os.path.join(dirpath, fn[:-4] + '.ps')
                    if os.path.exists(ps):
                        r2 = subprocess.run(['ps2pdf', ps, pdf], cwd=dirpath,
                                            env=env, capture_output=True, timeout=TIMEOUT)
                        r = r2
                if r.returncode == 0 and os.path.exists(pdf):
                    ok.append(rel)
                else:
                    err = (r.stderr or b'').decode('utf-8', 'replace')[-400:]
                    log = os.path.join(dirpath, fn[:-4] + '.log')
                    tail = ''
                    if os.path.exists(log):
                        with open(log, encoding='utf-8', errors='replace') as lf:
                            tail = lf.read()[-600:]
                    failed.append((rel, engine, (err + tail)[-600:]))
                    continue
            except subprocess.TimeoutExpired:
                failed.append((rel, engine, 'TIMEOUT'))
                continue
            finally:
                clean_aux(dirpath)
    print(f"compiled OK: {len(ok)}\nskipped: {len(skipped)}\nfailed: {len(failed)}")
    for rel, eng, tail in failed:
        print(f"\n=== FAIL [{eng}] {rel}\n{tail}")
    return 0


if __name__ == '__main__':
    sys.exit(main())