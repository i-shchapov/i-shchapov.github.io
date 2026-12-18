# ivanshchapov.com

A small static site built from two data files:

- `cv/cv.yml`: papers, education, teaching, awards. The Typst CV (`cv/main.typ`) reads the same file.
- `site.yml`: the announcement strip, the home page intro and other site-level settings.

## Build

```bash
pip install -r requirements.txt
```

```bash
python build.py
```

```bash
python -m http.server -d dist
```

The site is written to `dist/`; the last command serves it at http://localhost:8000.

## Edit

- Add or change a paper: edit `cv/cv.yml`. Optional `keywords` show as the notes beside a paper.
- Change or hide the strip at the top: edit `announcement` in `site.yml` (empty hides it).
- Layout lives in `templates/`, styling in `static/site.css`.

## Deploy

Pushing to `main` runs `.github/workflows/deploy.yml`, which builds the site and commits it to the `gh-pages` branch.
