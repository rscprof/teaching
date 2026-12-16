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
    # Follow the document's *actual* local dependencies: \documentclass{X} pulls
    # in X.cls, \input/\include pull in F.tex (recursively). Scanning the whole
    # directory instead dragged XeLaTeX into plain pdflatex docs that merely sit
    # next to a fontspec-using .cls (questions.tex beside bilets.cls) -- and
    # XeLaTeX without fontspec mangles T2A Cyrillic into blank glyphs.
    blobs = [text]
    seen = set()
    i = 0
    while i < len(blobs):
        # strip comments so commented-out inputs/documentclass don't count
        code = '\n'.join(re.split(r'(?<!\\)%', line, maxsplit=1)[0]
                         for line in blobs[i].splitlines())
        i += 1
        deps = []
        for m in re.finditer(r'\\documentclass(?:\[[^\]]*\])?\{([^}]+)\}', code):
            for name in m.group(1).split(','):
                deps.append(name.strip() + '.cls')
        for m in re.finditer(r'\\(?:input|include)\{([^}]+)\}', code):
            name = m.group(1).strip()
            deps.append(name if name.endswith('.tex') else name + '.tex')
        for name in deps:
            p = os.path.join(dirpath, name)
            rp = os.path.realpath(p)
            if rp in seen or not os.path.exists(p):
                continue
            seen.add(rp)
            try:
                with open(p, encoding='utf-8', errors='replace') as af:
                    blobs.append(af.read())
            except OSError:
                pass
    aux = '\n'.join(blobs)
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
            if fn.startswith('template'):
                # internal stubs with |PROBLEM_x| / |INCLUDE| placeholders --
                # never standalone material (compiled they render placeholder junk)
                skipped.append(rel + ' (template)')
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