#!/usr/bin/env python3
"""Convert .docx/.doc sources inside mgkit/ to PDF (used by GitHub Actions).

Rules:
  - skip files that already have a .pdf twin (original published material);
  - conversion: LibreOffice headless (soffice --convert-to pdf), each file in
    an isolated user profile to avoid lock issues;
  - failures are logged but never abort the run — .docx sources are never
    linked on the site, only the resulting PDFs are.

Run:  python3 tools/compile_docx.py [dir]
"""
import os, subprocess, sys, time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = sys.argv[1] if len(sys.argv) > 1 else os.path.join(REPO, "mgkit")

SRC_EXT = ('.docx', '.doc')
TIMEOUT = 240


def main():
    ok, skipped, failed = [], [], []
    for dirpath, dirs, files in os.walk(TARGET):
        dirs.sort()
        for fn in sorted(files):
            if os.path.splitext(fn)[1].lower() not in SRC_EXT:
                continue
            src = os.path.join(dirpath, fn)
            rel = os.path.relpath(src, TARGET)
            pdf = os.path.join(dirpath, os.path.splitext(fn)[0] + '.pdf')
            if os.path.exists(pdf):
                skipped.append(rel)
                continue
            cmd = ['soffice', '--headless', '--norestore',
                   '-env:UserInstallation=file:///tmp/lo_profile_docx',
                   '--convert-to', 'pdf', '--outdir', dirpath, src]
            t0 = time.time()
            try:
                r = subprocess.run(cmd, capture_output=True, text=True,
                                   timeout=TIMEOUT)
            except FileNotFoundError:
                print('ERROR: soffice not found — install libreoffice-writer',
                      file=sys.stderr)
                return 1
            except subprocess.TimeoutExpired:
                failed.append((rel, 'TIMEOUT'))
                continue
            if r.returncode == 0 and os.path.exists(pdf):
                ok.append((rel, time.time() - t0))
            else:
                failed.append((rel, (r.stderr or r.stdout or '')[-400:]))
    print(f"docx->pdf OK: {len(ok)}\nskipped (pdf exists): {len(skipped)}"
          f"\nfailed: {len(failed)}")
    for rel, dt in ok:
        print(f"  OK   {rel} ({dt:.0f}s)")
    for rel, tail in failed:
        print(f"\n=== FAIL {rel}\n{tail}")
    return 0


if __name__ == '__main__':
    sys.exit(main())