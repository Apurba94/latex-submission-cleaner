"""Command-line interface for latex-submission-cleaner."""
import argparse

from .core import DEFAULT_COMMANDS, build_submission


def main(argv=None):
    ap = argparse.ArgumentParser(prog="latex-submission-cleaner",
                                 description="Flatten and clean a LaTeX project for arXiv/journal upload.")
    ap.add_argument("main_tex")
    ap.add_argument("-o", "--outdir", default="submission")
    ap.add_argument("--zip", help="also write this zip archive")
    ap.add_argument("--remove", default=",".join(DEFAULT_COMMANDS),
                    help="comma-separated commands to delete with their argument (default: %(default)s)")
    ap.add_argument("--no-bib", action="store_true", help="do not ship .bib files (ship the .bbl only)")
    args = ap.parse_args(argv)
    rep = build_submission(args.main_tex, args.outdir, tuple(c for c in args.remove.split(",") if c),
                           args.zip, keep_bib=not args.no_bib)
    print("Wrote %s/%s and %d supporting file(s)." % (args.outdir, rep["main"], len(rep["copied"])))
    for f in rep["copied"]:
        print("  + " + f)
    if rep["left_out"]:
        print("Not included (unused): " + ", ".join(rep["left_out"][:15]) + (" ..." if len(rep["left_out"]) > 15 else ""))
    if not rep["has_bbl"]:
        print("Note: no .bbl found; arXiv needs it if you use BibTeX. Compile once and rerun.")
    if rep["todo_left"]:
        print("WARNING: %d TODO/??? marker(s) remain in the text." % rep["todo_left"])
    return 0
