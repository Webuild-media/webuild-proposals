#!/usr/bin/env python3
"""Generate a WeBuild Media proposal page and matching agreement page.

Example:
  python3 generate.py \\
    --first-name Sam \\
    --full-name "Sam Example" \\
    --company "Example Homes Pty Ltd" \\
    --notes "EXAMPLE DATA: most work comes through word of mouth." \\
    --sample

Output (in --output-dir, default ./docs, which GitHub Pages serves):
  wbm-proposal-{kebab-company}-{unix-ms}.html
  wbm-agreement-{kebab-company}-{unix-ms}.html
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TEMPLATES = ROOT / "templates"
ASSETS = ROOT / "assets"
TZ = dt.timezone(dt.timedelta(hours=8))  # Australia/Perth (AWST, no DST)


def data_uri(path: Path, mime: str | None = None) -> str:
    suffix = path.suffix.lower()
    mime = mime or {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".gif": "image/gif",
        ".svg": "image/svg+xml",
        ".ico": "image/x-icon",
        ".woff2": "font/woff2",
        ".woff": "font/woff",
    }.get(suffix, "application/octet-stream")
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def kebab(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "client"


def parse_date(value: str | None) -> dt.date:
    if not value:
        return dt.datetime.now(TZ).date()
    value = value.strip()
    for fmt in ("%Y-%m-%d", "%d %B %Y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return dt.datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise SystemExit(
        f"Could not parse date {value!r}. Use YYYY-MM-DD or '27 November 2026'."
    )


def format_date(day: dt.date) -> str:
    return f"{day.day} {day.strftime('%B %Y')}"


def font_css() -> str:
    anton = data_uri(ASSETS / "fonts" / "anton-latin.woff2")
    epi = data_uri(ASSETS / "fonts" / "epilogue-latin.woff2")
    epi_i = data_uri(ASSETS / "fonts" / "epilogue-italic-latin.woff2")
    return f"""
@font-face{{font-family:'Anton';font-style:normal;font-weight:400;font-display:swap;
  src:url({anton}) format('woff2');}}
@font-face{{font-family:'Epilogue';font-style:normal;font-weight:300 800;font-display:swap;
  src:url({epi}) format('woff2');}}
@font-face{{font-family:'Epilogue';font-style:italic;font-weight:400;font-display:swap;
  src:url({epi_i}) format('woff2');}}
"""



def company_hero(name: str) -> str:
    """Keep common legal suffixes on one line in the Anton hero headline."""
    escaped = html.escape(name)
    return re.sub(
        r"(?i)(\s+)((?:pty\.?\s*ltd\.?|limited|inc\.?|llc))$",
        r'\1<span style="white-space:nowrap">\2</span>',
        escaped,
    )

def notes_html(raw: str) -> str:
    raw = raw.strip()
    if not raw:
        return ""
    # Split on blank lines first; if it's a single block, split on newlines.
    blocks = [b.strip() for b in re.split(r"\n\s*\n", raw) if b.strip()]
    if len(blocks) == 1:
        lines = [ln.strip().lstrip("•-—→").strip() for ln in raw.splitlines() if ln.strip()]
    else:
        lines = blocks
    items = []
    for line in lines:
        items.append(
            f'<div class="insight-line"><span>→</span>{html.escape(line)}</div>'
        )
    body = "\n".join(items)
    return f"""
    <div class="insight reveal">
      <div class="kicker" style="font-size:10px;font-weight:700;letter-spacing:.16em;text-transform:uppercase;color:var(--accent);margin-bottom:14px;">From our conversation</div>
      {body}
    </div>
    """


def client_logo_block(logo_path: Path | None) -> str:
    if not logo_path:
        return ""
    uri = data_uri(logo_path)
    return (
        '<div class="divider"></div>'
        f'<img class="client-logo" src="{uri}" alt="Client logo">'
    )


def fill(template: str, mapping: dict[str, str]) -> str:
    out = template
    for key, value in mapping.items():
        out = out.replace("{{" + key + "}}", value)
    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", out)
    if leftover:
        raise SystemExit(f"Unreplaced placeholders: {', '.join(sorted(set(leftover)))}")
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Generate a WeBuild Media proposal and agreement HTML pair."
    )
    p.add_argument("--first-name", required=True, help="Client first name, e.g. Sam")
    p.add_argument("--full-name", required=True, help="Client full name, e.g. Sam Example")
    p.add_argument("--company", required=True, help="Company name, e.g. Example Homes Pty Ltd")
    p.add_argument("--logo", type=Path, default=None, help="Optional path to the client's logo")
    p.add_argument("--notes", default="", help="Optional discovery-call notes (paragraphs or bullet lines)")
    p.add_argument("--notes-file", type=Path, default=None, help="Optional file of discovery-call notes")
    p.add_argument("--date", default=None, help="Proposal date (YYYY-MM-DD or '27 November 2026'). Defaults to today in AWST.")
    p.add_argument("--output-dir", type=Path, default=ROOT / "docs", help="Directory for the generated HTML files (docs/ is what GitHub Pages serves)")
    p.add_argument("--sample", action="store_true", help="Add an 'EXAMPLE DATA' banner (use for the fictional sample)")
    p.add_argument("--abn", default="[ABN]", help="WeBuild Media ABN. Default is the placeholder [ABN].")
    p.add_argument("--no-draft-banner", action="store_true", help="Omit the draft banner on the agreement (not recommended until legally reviewed)")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.logo and not args.logo.is_file():
        raise SystemExit(f"Logo not found: {args.logo}")
    notes = args.notes
    if args.notes_file:
        notes = args.notes_file.read_text(encoding="utf-8")

    day = parse_date(args.date)
    now_ms = int(time.time() * 1000)
    slug = kebab(args.company)
    ref = f"WBM-{str(now_ms)[-6:]}"
    proposal_name = f"wbm-proposal-{slug}-{now_ms}.html"
    agreement_name = f"wbm-agreement-{slug}-{now_ms}.html"

    sample_banner = ""
    if args.sample:
        sample_banner = (
            '<div class="sample-banner"><strong>EXAMPLE PROPOSAL — sample data only.</strong> '
            "This is a fictional client for review, not a real enquiry.</div>"
        )
    draft_banner = ""
    if not args.no_draft_banner:
        draft_banner = (
            '<div class="draft-banner"><strong>DRAFT — for review, not legal advice.</strong> '
            "This agreement has not been legally reviewed and must not be treated as a final contract.</div>"
        )

    mapping = {
        "COMPANY": html.escape(args.company),
        "COMPANY_HERO": company_hero(args.company),
        "CLIENT_FIRST": html.escape(args.first_name),
        "CLIENT_FULL": html.escape(args.full_name),
        "COMPANY_JS": json.dumps(args.company),
        "CLIENT_FULL_JS": json.dumps(args.full_name),
        "DATE_DISPLAY": format_date(day),
        "TODAY_ISO": day.isoformat(),
        "AGREEMENT_HREF": agreement_name,
        "PROPOSAL_HREF": proposal_name,
        "REF": ref,
        "ABN": html.escape(args.abn),
        "YEAR": str(day.year),
        "FONT_CSS": font_css(),
        "SHARED_CSS": (TEMPLATES / "shared.css").read_text(encoding="utf-8"),
        "FAVICON": data_uri(ASSETS / "favicon.png"),
        "WORDMARK": data_uri(ASSETS / "WBMwordmark.png"),
        "LOGO_MARK": data_uri(ASSETS / "WBMlogo.png"),
        "IMG_BRENDAN": data_uri(ASSETS / "portraits" / "brendan.jpg", "image/jpeg"),
        "IMG_LUKE": data_uri(ASSETS / "portraits" / "luke.jpg", "image/jpeg"),
        "IMG_JAMES": data_uri(ASSETS / "portraits" / "james.jpg", "image/jpeg"),
        "CLIENT_LOGO_BLOCK": client_logo_block(args.logo),
        "NOTES_SECTION": notes_html(notes),
        "SAMPLE_BANNER": sample_banner,
        "DRAFT_BANNER": draft_banner,
    }

    proposal_map = dict(mapping)
    proposal_map["BODY_CLASS"] = "has-banner" if args.sample else ""
    agreement_map = dict(mapping)
    agreement_map["BODY_CLASS"] = "has-banner" if (args.sample or not args.no_draft_banner) else ""
    proposal = fill((TEMPLATES / "proposal.html").read_text(encoding="utf-8"), proposal_map)
    agreement = fill((TEMPLATES / "agreement.html").read_text(encoding="utf-8"), agreement_map)

    out_dir = args.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    proposal_path = out_dir / proposal_name
    agreement_path = out_dir / agreement_name
    proposal_path.write_text(proposal, encoding="utf-8")
    agreement_path.write_text(agreement, encoding="utf-8")

    print(f"Wrote {proposal_path}")
    print(f"Wrote {agreement_path}")
    print(f"Ref {ref}  ·  {format_date(day)}  ·  {args.company}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
