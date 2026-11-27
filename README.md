# WeBuild Media proposals

Personalised proposal and draft agreement pages for WeBuild Media, served at [proposals.webuildmedia.com.au](https://proposals.webuildmedia.com.au).

This repository is public (needed for GitHub Pages on the free plan). Individual proposal URLs are not linked from the homepage, and pages are marked `noindex`. Treat links as unlisted, not secret.

## Generate a proposal

From this repository:

```bash
python3 generate.py \
  --first-name Sam \
  --full-name "Sam Example" \
  --company "Example Homes Pty Ltd" \
  --notes "Optional notes from the discovery call." \
  --logo /path/to/logo.png \
  --date "27 November 2026"
```

Required: `--first-name`, `--full-name`, `--company`.

Optional:

- `--logo` — client logo (PNG, JPG or WebP)
- `--notes` or `--notes-file` — discovery-call notes, shown under “From our conversation”
- `--date` — `YYYY-MM-DD` or `27 November 2026` (defaults to today, AWST)
- `--sample` — adds an “EXAMPLE DATA” banner (use only for fictional samples)
- `--abn` — defaults to the placeholder `[ABN]`
- `--output-dir` — defaults to `docs/` (the folder GitHub Pages serves)

For a fictional sample that must not be published, write it to `examples/` instead:

```bash
python3 generate.py --first-name Sam --full-name "Sam Example" \
  --company "Example Homes Pty Ltd" --sample --output-dir examples
```

## Where files go

- `generate.py`, `templates/`, `assets/` — the generator (not the live site root)
- `docs/` — the GitHub Pages site. Generated proposals belong here.
- `examples/` — local samples only; not served by Pages

Each run writes two files into the output directory:

- `wbm-proposal-{kebab-company}-{unix-ms}.html`
- `wbm-agreement-{kebab-company}-{unix-ms}.html`

The proposal’s “Review & Sign Agreement” buttons link to the agreement sitting beside it. Fonts, logos and portraits are embedded, so the files are self-contained.

Signing on the agreement page is a preview only: it stays in the browser and is not sent anywhere.

## Publish

Live proposals are served from the `main` branch, `docs/` folder.

1. Generate the proposal (default output is `docs/`).
2. Commit the new HTML files and push to `main`:

```bash
git add docs/wbm-proposal-….html docs/wbm-agreement-….html
git commit -m "Add proposal for Client Company"
git push origin main
```

3. After a short GitHub Pages build, the proposal is at:

```
https://proposals.webuildmedia.com.au/wbm-proposal-{kebab-company}-{unix-ms}.html
https://proposals.webuildmedia.com.au/wbm-agreement-{kebab-company}-{unix-ms}.html
```

Until the custom domain’s DNS is in place, the same files are also at:

```
https://webuild-media.github.io/webuild-proposals/wbm-proposal-{kebab-company}-{unix-ms}.html
```

The agreement draft is for review. It is not legal advice and should be checked before it is used with a real client.
