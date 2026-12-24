#!/usr/bin/env python3
"""python3 build.py examples/rain          build the book in InDesign
python3 build.py examples/rain --facts  only check the files and print the numbers you can use in the text"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from kit import patterns, prepare

KIT = Path(__file__).resolve().parent / "kit"


def indesign():
    apps = sorted(glob.glob("/Applications/Adobe InDesign */Adobe InDesign*.app"))
    if not apps:
        raise prepare.BookError("Adobe InDesign was not found in /Applications.")
    return Path(apps[-1]).stem


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_indesign(out):
    script = f"""on run argv
  set theScript to POSIX file (item 1 of argv) as alias
  set theFolder to item 2 of argv
  with timeout of 280 seconds
    tell application "{indesign()}"
      set theResult to do script theScript language javascript with arguments {{theFolder}}
    end tell
  end timeout
  return theResult
end run"""
    r = subprocess.run(["osascript", "-e", script, str(KIT / "book.jsx"), str(out)], capture_output=True, text=True)
    if r.returncode:
        raise prepare.BookError("InDesign stopped: " + re.sub(r"^.*got an error: ", "", r.stderr.strip()))
    return json.loads(r.stdout)


def check(result, pdf):
    bad = [f"Text does not fit on {t}" for t in result["overset"]] + [f"Font missing: {f}" for f in result["missing_fonts"]]
    if result["min_ppi"] < 150:
        bad.append(f"A picture has only {result['min_ppi']} ppi at its printed size. Use a larger one.")
    if shutil.which("pdftotext"):
        text = subprocess.run(["pdftotext", str(pdf), "-"], capture_output=True, text=True).stdout
        bad += [f"Leftover in the text: {w}" for w in re.findall(r"\{\w*\}|undefined|NaN", text)]
        fonts = subprocess.run(["pdffonts", str(pdf)], capture_output=True, text=True).stdout.splitlines()[2:]
        bad += [f"Font not embedded: {f.split()[0]}" for f in fonts if f.split()[-5] != "yes"]
    else:
        print("note: poppler is not installed, so previews and PDF checks were skipped (brew install poppler)")
    return bad


def build(folder):
    folder = Path(folder).resolve()
    book, theme, words, warnings = prepare.load(folder)
    out = folder / "out"
    (out / "Links").mkdir(parents=True, exist_ok=True)
    (out / "Document fonts").mkdir(exist_ok=True)
    for f in (KIT / "fonts").glob("[!.]*.ttf"):
        shutil.copyfile(f, out / "Document fonts" / f.name)
    shutil.copyfile(KIT / "base.idml", out / "base.idml")
    for name in patterns.NAMES:
        own = folder / "images" / f"{name}.jpg"
        if own.exists():
            shutil.copyfile(own, out / "Links" / f"{name}.jpg")
        else:
            patterns.draw(book["content"]["pattern"], name, theme).save(out / "Links" / f"{name}.jpg", quality=93, dpi=(300, 300))
    (out / "book.json").write_text(json.dumps(book), "utf-8")
    result = run_indesign(out)
    stamp, final = out / ".last-build", out / "report.indd"
    if final.exists() and (not stamp.exists() or stamp.read_text() != digest(final)):  # edited by hand since the last build
        keep = out / f"report-edited-{dt.datetime.now():%Y%m%d-%H%M%S}.indd"
        final.rename(keep)
        print(f"kept your edited file as {keep.name}")
    for ext in ("indd", "idml", "pdf"):
        (out / f"building.{ext}").replace(out / f"report.{ext}")
    stamp.write_text(digest(final))
    (out / "base.idml").unlink()
    if shutil.which("pdftoppm"):
        (out / "preview").mkdir(exist_ok=True)
        subprocess.run(["pdftoppm", "-r", "72", "-png", str(out / "report.pdf"), str(out / "preview/spread")], check=True)
    return out, warnings, check(result, out / "report.pdf")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("folder")
    a.add_argument("--facts", action="store_true")
    a = a.parse_args()
    try:
        if a.facts:
            _, _, words, warnings = prepare.load(a.folder)
            print("\n".join(f"{{{k}}}".ljust(20) + v for k, v in words.items()))
            problems = []
        else:
            out, warnings, problems = build(a.folder)
            print(f"built {out / 'report.indd'}")
    except prepare.BookError as e:
        sys.exit(f"error: {e}")
    for w in warnings:
        print("warning:", w)
    for p in problems:
        print("FAIL:", p)
    if not a.facts and not problems:
        print("checks passed: text fits, fonts found, pictures sharp enough")
    sys.exit(bool(problems))


if __name__ == "__main__":
    main()
