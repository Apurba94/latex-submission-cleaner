# latex-submission-cleaner

**One command from messy working directory to a clean arXiv/journal upload: comments and
TODO notes removed, `\input`s flattened, and only the figures, styles and bibliography files
actually used, zipped.**

Part of the *Research Automation Toolkit*: 100 open tools for daily research work.

## Why

arXiv makes LaTeX sources public, comments included. Researchers regularly leak private remarks
("% reviewer 2 is wrong", "% old results, don't trust") and unused draft figures. Journals ask
for a single flattened `.tex`. Doing this by hand right before a deadline is error-prone.

## Features

- Removes `%` comments safely (keeps `\%`, `\\%`, verbatim/listings) and comment-only lines
- Deletes `\todo{...}`, `\note{}`, `\fixme{}`, `\hl{}`... with nested braces and optional arguments;
  removes `comment` environments
- Flattens `\input`/`\include` into the main file
- Copies only referenced graphics (honours `\graphicspath`, extension-less names), `.bib`,
  local `.sty`/`.cls`/`.bst`, and the `.bbl` (required by arXiv)
- Lists unused files left out, warns about remaining `TODO`/`???`; optional zip

## Usage

```bash
pip install .
latex-submission-cleaner paper/main.tex -o arxiv_upload --zip arxiv.zip
latex-submission-cleaner main.tex --remove todo,revision,hl --no-bib
```

Always compile the cleaned folder once before uploading.

## Testing

```bash
python -m unittest discover -s tests -t .
```

## License

MIT (c) JANIN A APURBA
