#!/usr/bin/env python3
"""Build the website into dist/ from cv/cv.yml, site.yml and templates/."""

import re
import shutil
import subprocess
from datetime import datetime
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, select_autoescape
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
CV_PDF = "resources/cv.pdf"
SWATCHES = ["#C8D3BF", "#E4C9BE", "#E6DCA8", "#D2CCDC", "#C3D2DA"]


def load_yaml(path):
    # Tabs are not valid YAML indentation; the CV file has had them before.
    return yaml.safe_load(path.read_text(encoding="utf-8").replace("\t", "    "))


def endash(text):
    """'2019 - 2021' -> '2019 – 2021'."""
    return re.sub(r"\s-\s", " – ", str(text))


def cv_updated():
    """Date of the last commit that touched cv/cv.yml, e.g. '29 September 2025'."""
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", "cv/cv.yml"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.strip()
        day = datetime.strptime(out, "%Y-%m-%d")
        return f"{day.day} {day:%B %Y}"
    except (OSError, ValueError, subprocess.CalledProcessError):
        return ""


def prepare(cv):
    """Number the papers and attach links, status and talks to each."""
    talks = {p["paper"]: p.get("talks") or [] for p in cv.get("presentations") or []}
    groups = [
        ("jmp", "Job market paper", cv.get("JMP") or []),
        ("publications", "Publications", cv.get("publications") or []),
        ("working", "Working papers", cv.get("working-papers") or []),
    ]
    number = 0
    for key, _, papers in groups:
        for paper in papers:
            number += 1
            paper["no"] = f"{number:02d}"
            paper["swatch"] = SWATCHES[(number - 2) % len(SWATCHES)]
            # Local PDFs first, then external pages such as SSRN.
            paper["links"] = sorted(
                paper.get("urls") or [], key=lambda u: u["href"].startswith("http")
            )
            paper["link"] = paper["links"][0]["href"] if paper["links"] else ""
            paper["talks"] = talks.get(paper["title"], [])
            paper["status"] = paper.get("status") or (
                "Working paper" if key == "working" else ""
            )
    sections = [{"key": k, "title": t, "papers": p} for k, t, p in groups if p]
    wip = cv.get("works-in-progress") or []
    if wip:
        sections.append({"key": "wip", "title": "Works in progress", "papers": wip})
    for i, section in enumerate(sections, 1):
        section["count"] = f"{i:02d} / {len(sections):02d}"
    return sections


def copy_linked_files(cv):
    """Copy the CV PDF and every local file a paper links to. Nothing else in
    resources/ is published, so old drafts kept there stay private."""
    linked = {CV_PDF}
    for key in ("JMP", "publications", "working-papers", "works-in-progress"):
        for paper in cv.get(key) or []:
            for url in paper.get("urls") or []:
                if not re.match(r"[a-z]+:", url["href"]):
                    linked.add(url["href"])
    for href in sorted(linked):
        source = ROOT / href
        if not source.is_file():
            raise SystemExit(f"cv/cv.yml links to {href}, which does not exist")
        target = DIST / href
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)


def build_portrait(source, target):
    """Crop the photo to 4:5, convert to greyscale and shrink it for the web."""
    image = ImageOps.exif_transpose(Image.open(source)).convert("L")
    image = ImageOps.fit(image, (1000, 1250), Image.LANCZOS, centering=(0.5, 0.5))
    image.save(target, quality=82, optimize=True, progressive=True)


def main():
    site = load_yaml(ROOT / "site.yml")
    cv = load_yaml(ROOT / "cv" / "cv.yml")
    site["url"] = site["url"].rstrip("/")
    sections = prepare(cv)

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    copy_linked_files(cv)
    shutil.copy(ROOT / "static" / "site.css", DIST / "assets" / "site.css")
    build_portrait(ROOT / site["portrait"], DIST / "assets" / "portrait.jpg")

    env = Environment(
        loader=FileSystemLoader(ROOT / "templates"),
        autoescape=select_autoescape(["html"]),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["endash"] = endash
    context = {
        "site": site,
        "cv": cv,
        "me": cv["identity"],
        "sections": sections,
        "cv_updated": cv_updated(),
    }
    pages = {"index.html": "index.html", "CV.html": "cv.html", "404.html": "404.html"}
    for target, template in pages.items():
        html = env.get_template(template).render(page=target, **context)
        (DIST / target).write_text(html, encoding="utf-8")

    cname = ROOT / "CNAME"
    if cname.exists():
        shutil.copy(cname, DIST / "CNAME")
    (DIST / ".nojekyll").write_text("")
    (DIST / "robots.txt").write_text(f"Sitemap: {site['url']}/sitemap.xml\n")
    urls = "".join(
        f"  <url><loc>{site['url']}/{p}</loc></url>\n" for p in ("", "CV.html")
    )
    (DIST / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{urls}</urlset>\n"
    )
    print(f"Built {len(pages)} pages into {DIST.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
