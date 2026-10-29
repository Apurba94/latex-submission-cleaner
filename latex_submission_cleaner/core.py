"""Comment stripping, TODO removal, flattening and copying only the files actually used."""
import os
import re
import shutil
import zipfile

DEFAULT_COMMANDS = ("todo", "note", "fixme", "comment", "marginpar", "TODO", "hl")
GRAPHIC_EXT = (".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg")


def strip_comments(text):
    """Remove % comments (keeping escaped \\% and verbatim environments), and comment-only lines."""
    out, in_verb = [], False
    for line in text.split("\n"):
        if re.search(r"\\begin\{(verbatim|lstlisting|minted)\}", line):
            in_verb = True
        if in_verb:
            out.append(line)
            if re.search(r"\\end\{(verbatim|lstlisting|minted)\}", line):
                in_verb = False
            continue
        m = re.search(r"(?<!\\)(?:\\\\)*%", line)
        if m:
            stripped = line[:m.start() + len(m.group(0)) - 1]
            if not stripped.strip():
                continue                     # drop lines that were only a comment
            line = stripped + "%"            # keep '%' to preserve no-space line joins
        out.append(line)
    text = "\n".join(out)
    return re.sub(r"\n{3,}", "\n\n", text)


def _balanced_end(text, i):
    depth = 0
    for j in range(i, len(text)):
        if text[j] == "{" and text[j - 1] != "\\":
            depth += 1
        elif text[j] == "}" and text[j - 1] != "\\":
            depth -= 1
            if depth == 0:
                return j + 1
    raise ValueError("unbalanced braces after offset %d" % i)


def remove_commands(text, names=DEFAULT_COMMANDS):
    """Delete \\name[opt]{balanced argument} for each command name (e.g. \\todo{...})."""
    pat = re.compile(r"\\(%s)\*?\s*(\[[^\]]*\])?\s*\{" % "|".join(map(re.escape, names)))
    while True:
        m = pat.search(text)
        if not m:
            return text
        end = _balanced_end(text, m.end() - 1)
        text = text[:m.start()] + text[end:]


def remove_environments(text, names=("comment",)):
    for n in names:
        text = re.sub(r"\\begin\{%s\}.*?\\end\{%s\}\n?" % (re.escape(n), re.escape(n)), "", text, flags=re.S)
    return text


def clean_tex(text, commands=DEFAULT_COMMANDS):
    text = strip_comments(text)
    text = remove_environments(text)
    return remove_commands(text, commands)


def _resolve(base, name, exts):
    cand = os.path.join(base, name)
    if os.path.isfile(cand):
        return cand
    for e in exts:
        if os.path.isfile(cand + e):
            return cand + e
    return None


def flatten(path, root, seen=None):
    """Inline \\input/\\include recursively. Paths are relative to the root directory, like LaTeX."""
    seen = seen if seen is not None else set()
    with open(path, encoding="utf-8", errors="replace") as fh:
        text = strip_comments(fh.read())

    def repl(m):
        f = _resolve(root, m.group(2).strip(), (".tex",))
        if not f or f in seen:
            return m.group(0)
        seen.add(f)
        body = flatten(f, root, seen)
        return ("\\clearpage\n" if m.group(1) == "include" else "") + body
    return re.sub(r"\\(input|include)\s*\{([^}]+)\}", repl, text)


def referenced_files(tex, root):
    """Files a flattened document needs: graphics, bib files, .bbl, local .sty/.cls/.bst."""
    needed = set()
    gpaths = [""] + [g.strip("{} ") for g in re.findall(r"\{([^{}]*)\}", " ".join(re.findall(r"\\graphicspath\s*\{(.*?)\}\s*$", tex, re.M)))]
    for name in re.findall(r"\\includegraphics\*?\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", tex):
        for gp in gpaths:
            f = _resolve(root, os.path.join(gp, name.strip()), GRAPHIC_EXT)
            if f:
                needed.add(f)
                break
    for group in re.findall(r"\\(?:bibliography|addbibresource)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", tex):
        for b in group.split(","):
            f = _resolve(root, b.strip(), (".bib",))
            if f:
                needed.add(f)
    for kind, ext in (("usepackage", ".sty"), ("documentclass", ".cls"), ("bibliographystyle", ".bst")):
        for group in re.findall(r"\\%s\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}" % kind, tex):
            for p in group.split(","):
                f = _resolve(root, p.strip(), (ext,))
                if f:
                    needed.add(f)
    return needed


def build_submission(main_tex, outdir, commands=DEFAULT_COMMANDS, zip_path=None, keep_bib=True):
    """Write a flattened, cleaned main .tex plus every needed file into outdir. Returns a report dict."""
    root = os.path.dirname(os.path.abspath(main_tex))
    tex = clean_tex(flatten(os.path.abspath(main_tex), root), commands)
    needed = referenced_files(tex, root)
    stem = os.path.splitext(os.path.basename(main_tex))[0]
    bbl = os.path.join(root, stem + ".bbl")
    if os.path.exists(bbl):
        needed.add(bbl)        # arXiv does not run BibTeX: ship the .bbl
    if not keep_bib:
        needed = {f for f in needed if not f.endswith(".bib")}
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, os.path.basename(main_tex)), "w", encoding="utf-8") as fh:
        fh.write(tex)
    copied = []
    for f in sorted(needed):
        rel = os.path.relpath(f, root)
        dest = os.path.join(outdir, rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if f.endswith((".sty", ".cls")) or not f.endswith(".tex"):
            shutil.copy2(f, dest)
        copied.append(rel)
    all_files = {os.path.relpath(os.path.join(dp, n), root) for dp, _, ns in os.walk(root) for n in ns
                 if not os.path.abspath(dp).startswith(os.path.abspath(outdir))}
    left_out = sorted(f for f in all_files if f not in copied and f != os.path.basename(main_tex)
                      and not f.endswith(".tex"))
    if zip_path:
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for dp, _, ns in os.walk(outdir):
                for n in ns:
                    full = os.path.join(dp, n)
                    z.write(full, os.path.relpath(full, outdir))
    return {"main": os.path.basename(main_tex), "copied": copied, "left_out": left_out,
            "has_bbl": os.path.exists(bbl), "todo_left": len(re.findall(r"\bTODO\b|\?\?\?", tex))}
