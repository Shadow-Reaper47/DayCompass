"""Keep the single embedded planner script and its CSP digest in sync."""
from argparse import ArgumentParser
from base64 import b64encode
from hashlib import sha256
from pathlib import Path
import re

parser = ArgumentParser(description=__doc__)
parser.add_argument("--update", action="store_true", help="Write the digest after editing the planner")
args = parser.parse_args()
page = Path(__file__).resolve().parents[1] / "web/index.html"
html = page.read_text(encoding="utf-8")
scripts = re.findall(r"<script>(.*?)</script>", html, re.DOTALL)
if len(scripts) != 1:
    raise SystemExit("Expected exactly one embedded planner script")
digest = b64encode(sha256(scripts[0].encode("utf-8")).digest()).decode("ascii")
rule = f"script-src 'sha256-{digest}' 'wasm-unsafe-eval';"
updated, count = re.subn(r"script-src [^;]+;", rule, html)
if count != 1:
    raise SystemExit("Expected exactly one script policy")
if updated != html:
    if not args.update:
        raise SystemExit("After reviewing the script change run python3 scripts/script_policy.py --update")
    page.write_text(updated, encoding="utf-8")
