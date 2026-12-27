"""Build DayCompass's illustrated history from the original PDF and newer changelog entries."""
import argparse
import re
import subprocess
from pathlib import Path

import pymupdf as pdf

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/history/through-rc5.pdf"
OUTPUT = ROOT / "docs/DayCompass-Development-History.pdf"
REPO = "https://github.com/Shadow-Reaper47/DayCompass"
MARKER = "## [0.3.0-rc.5]"
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def rgb(code):
    return tuple(bytes.fromhex(code)[i] / 255 for i in range(3))


INK, GREEN, GRAY, LINE, PAPER, MINT = map(rgb, [
    "153d36", "13634d", "48635d", "caddd3", "fcfcf8", "e3f2e9",
])


def updates(markdown):
    """Everything before RC 5 belongs to the generated part, newest entry first."""
    head, marker, _ = markdown.partition(MARKER)
    if not marker:
        raise ValueError("Keep the RC 5 heading as the boundary of the archived guide.")
    return head.split("\n## ")[1:]


def chapters(entries):
    for entry in reversed(entries):
        heading, _, body = entry.partition("\n")
        match = LINK.match(heading)
        if not match:
            raise ValueError("Use ## [version](release or PR link) · Title for each update.")
        version, url = match.groups()
        title = heading[match.end():].strip(" ·")
        parts = re.split(r"^### ", body, flags=re.M)
        if parts[0].strip():
            parts[0] = title + "\n" + parts[0]
        if not any(p.strip() for p in parts):
            raise ValueError(f"Describe the changes for {version}.")
        for part in parts:
            if part.strip():
                name, _, content = part.partition("\n")
                yield version, url, name.strip(), content.strip()


def text(page, x, y, value, size=11, font="helv", color=INK, right=False):
    width = pdf.get_text_length(value, fontname=font, fontsize=size)
    left = x - width if right else x
    if left < 40 or left + width > 571:
        raise ValueError(f"Shorten this line in CHANGELOG.md: {value}")
    page.insert_text((left, y), value, fontsize=size, fontname=font, color=color)
    return width


def paragraph(page, y, value, size=12, color=INK):
    # Explicit wrapping makes overflow fail the build instead of clipping the guide.
    line = ""
    for word in LINK.sub(r"\1", value).replace("**", "").replace("`", "").split():
        candidate = (line + " " + word).strip()
        if pdf.get_text_length(candidate, fontsize=size) > 526:
            text(page, 42, y, line, size, color=color)
            y += size + 4
            line = word
        else:
            line = candidate
    if line:
        text(page, 42, y, line, size, color=color)
        y += size + 4
    return y


def link(page, x, y, label, url):
    if not url.startswith("https://"):
        url = REPO + "/blob/main/" + url
    width = text(page, x, y, label, 10, "hebo", GREEN)
    page.draw_line((x, y+2), (x+width, y+2), color=GREEN, width=.6)
    page.insert_link({"kind": pdf.LINK_URI, "uri": url, "from": pdf.Rect(x, y-11, x+width, y+4)})
    return x + width + 26


def gallery(page, images, y):
    if not 1 <= len(images) <= 3:
        raise ValueError("Use one to three screenshots in a gallery.")
    step = 528 / len(images)
    for i, (caption, path) in enumerate(images):
        image = (ROOT / path).resolve()
        if not image.is_relative_to(BASE.parent) or image.suffix != ".png":
            raise ValueError("Gallery images must be PNGs under docs/history/.")
        mid = 42 + step * (i + .5)
        area = pdf.Rect(mid-step/2+4, y, mid+step/2-4, y+292)
        page.insert_image(area, filename=str(image))
        width = pdf.get_text_length(caption, fontname="hebo", fontsize=10)
        if width > step - 6:
            raise ValueError(f"Shorten caption: {caption}")
        text(page, mid-width/2, y+310, caption, 10, "hebo", GRAY)
    return y + 342


def append_chapter(doc, version, url, name, content):
    page = doc.new_page(width=612, height=864)
    page.draw_rect(page.rect, color=None, fill=PAPER)
    page.draw_circle((53,38), 11, color=None, fill=GREEN)
    for sign, shade in [(1, rgb("f6af59")), (-1, rgb("ffffff"))]:
        page.draw_polyline([(53+6*sign,38-8*sign), (50,36), (56,40)], color=None, fill=shade)
    text(page, 72, 43, "DayCompass", 15, "tibo")
    text(page, 570, 41, f"DEVELOPMENT HISTORY     /     {len(doc):02}", 9, "hebo", GRAY, True)
    page.draw_line((42,62), (570,62), color=LINE)
    text(page, 42, 90, version.upper(), 11, "hebo", GREEN)
    text(page, 42, 130, name, 30, "tiro")
    y = 158
    links = [("View update", url)]
    for line in content.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("!["):
            y = gallery(page, LINK.findall(line), y)
        elif line.startswith("[") and LINK.match(line):
            links.extend(LINK.findall(line))
        elif line.startswith("- "):
            title = re.match(r"^- \*\*(.+?)\*\*\s*", line)
            if title:
                text(page, 42, y, title[1], 12.5, "hebo", GREEN)
                y += 17
            y = paragraph(page, y, line[title.end():] if title else line[2:], 11.5) + 9
        else:
            y = paragraph(page, y, line, 12.5, GRAY) + 6
    if y > 791 or not content:
        raise ValueError(f"Check the length of {name!r}. Split long updates using ### headings.")
    x = 42
    for label, target in links:
        x = link(page, x, 792, label, target)
    page.draw_line((42,811), (570,811), color=LINE)
    link(page, 42, 834, "DayCompass on GitHub", REPO)


def build(entries):
    with pdf.open(BASE) as doc:
        toc = doc.get_toc()
        original = len(doc)
        latest = None
        for version, url, name, content in chapters(entries):
            if version != latest:
                latest, start = version, len(doc)
            append_chapter(doc, version, url, name, content)
            toc.append([1, name, len(doc)])
        if len(doc) == original:
            raise ValueError("Expected at least one update after RC 5.")
        # Keep the six original chapters, updating just the page totals and cover callout.
        for page in doc:
            if page.number < original:
                page.add_redact_annot((380,818,575,845), fill=PAPER)
                if page.number == 0:
                    page.add_redact_annot((52,721,565,788), fill=MINT)
                page.apply_redactions(images=0, graphics=0)
            text(page, 570, 834, f"DayCompass     /     {page.number+1} of {len(doc)}", 9, "helv", GRAY, True)
        cover = doc[0]
        text(cover, 59, 741, f"Latest update   /   {latest}", 12, "hebo", GREEN)
        text(cover, 59, 766, f"Pages 1-6 cover releases through RC 5. Jump to the latest update on page {start+1}.", 11)
        cover.insert_link({"kind":pdf.LINK_GOTO, "from":pdf.Rect(42,716,570,793),
                           "page":start, "to":pdf.Point(0,0)})
        doc.set_toc(toc)
        doc.set_metadata({"title":f"DayCompass | Development history from 0.1 to {latest}",
                          "author":"DayCompass project"})
        return doc.tobytes(garbage=4, deflate=True, no_new_id=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if the committed guide is stale.")
    parser.add_argument("--base", help="Require a history update when app files changed since this commit.")
    args = parser.parse_args()
    entries = updates((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"))
    version = (ROOT / "VERSION").read_text().strip().removeprefix("v")
    if version != "0.3.0-rc.5" and not any(e.startswith(f"[{version}]") for e in entries):
        raise SystemExit(f"Add {version} to CHANGELOG.md before publishing.")
    if args.base:
        def git(*cmd):
            return subprocess.check_output(["git", *cmd], cwd=ROOT, text=True)
        changed = git("diff", "--name-only", args.base, "HEAD", "--", "web", "android", "play",
                      "windows", "voice", "*.go", "go.mod", "go.sum", "VERSION", "downloads",
                      "build.sh", "setup.sh", "bundle.sh", "android.sh", "docs/releases")
        if changed and (entries == updates(git("show", args.base + ":CHANGELOG.md"))
                        or not git("diff", "--name-only", args.base, "HEAD", "--", OUTPUT.relative_to(ROOT))):
            raise SystemExit("App changes need an updated entry at the top of CHANGELOG.md.")
    result = build(entries)
    if args.check:
        if not OUTPUT.exists() or result != OUTPUT.read_bytes():
            raise SystemExit("Rebuild and commit the guide with python3 scripts/history.py")
    else:
        OUTPUT.write_bytes(result)
    print(f"{OUTPUT.name} verified against CHANGELOG.md")


if __name__ == "__main__":
    main()
