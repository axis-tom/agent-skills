# Agent Skills

Reusable agent skills, packaged as `SKILL.md` + `references/` + `scripts/`.
Every skill is validated and zipped by `scripts/package_skill.py`; pushes to
`main` build the zips and attach them to GitHub Releases.

## Skills

### us-patent-screening

US patent candidate screening for a product listing: BM25 retrieval over a
212-record snapshot of US utility/design patents, returning patent numbers,
titles, assignees, grant dates, matched terms, design figures and Google Patents
links. Candidate screening only — never an infringement or FTO conclusion.

- Source: [`skills/us-patent-screening`](skills/us-patent-screening)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/us-patent-screening-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/us-patent-screening-v0.1.0>
- Runtime: self-contained Python standard library; the release workflow fetches the 219 KB snapshot from Cloudflare before packaging. Local clones should download `skills/data/patents_us.json` into `skills/us-patent-screening/data/`.
- Boundary: US only, 212-record keyword snapshot; no global patents, claim construction, image similarity or infringement opinion. No match never means safe.

### text-trademark-detection

Real-register text trademark screening for e-commerce listings. Extracts
candidate phrases, matches them against a curated USPTO snapshot (plus optional
live USPTO lookups), and returns the matched mark, registration number, holder,
status, Nice classes, match tier and a 0–5 triage score. Honest coverage:
only `US` has text detection; `EM`/`EU` is reported as uncovered.

- Source: [`skills/text-trademark-detection`](skills/text-trademark-detection)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/text-trademark-detection-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/text-trademark-detection-v1.0.2>
- Install: unzip into `.opencode/skills/` (project) or `~/.config/opencode/skills/` (global), keeping `SKILL.md` at the folder root.
- Runtime: the zip contains a thin wrapper that calls the `novacomply` package. Run it from the repo root, or install the package first (`pip install -e .`).
- Boundary: text marks only, US only; not a legal opinion; no result ≠ safe to use.

### image-trademark-detection

Image trademark and copyright signal screening for e-commerce listings. Runs
offline OCR text trademark matching against the USPTO snapshot, stock-watermark
and rights-metadata checks, a 12-logo public-domain reference pack, perceptual
hash near-duplicate matching, and optional vision-model / reverse-image
providers. Missing critical layers degrade to `manual_review`; a logo match is
not an infringement finding.

- Source: [`skills/image-trademark-detection`](skills/image-trademark-detection)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/image-trademark-detection-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/image-trademark-detection-v0.1.1>
- Install: unzip into `.opencode/skills/` (project) or `~/.config/opencode/skills/` (global), keeping `SKILL.md` at the folder root.
- Runtime: the zip contains a thin wrapper that calls the `novacomply` package and its data files. Install the package and OCR extras (`pip install -e ".[image]"`), or run from the repo root.
- Boundary: visible evidence only; US text marks only; not a legal opinion; no result does not mean licensed.

### listing-compliance

Listing compliance review against real US and EU rules: FTC Act §5, FTC Green
Guides, Made in USA, FDA device claims, FCC Part 15, California Prop 65, USPTO
trademarks, plus GPSR, RED, RoHS, WEEE, energy labelling, CE marking and EU
green claims. Returns `pass` / `block` / `manual_review` with field-level
findings, policy citations and trademark evidence.

- Source: [`skills/listing-compliance`](skills/listing-compliance)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/listing-compliance-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/listing-compliance-v1.0.1>
- Install: unzip into `.opencode/skills/` (project) or `~/.config/opencode/skills/` (global), keeping `SKILL.md` at the folder root.
- Runtime: the zip contains scripts that import the `novacomply` package. Run from the repo root or install the package first.
- Boundary: listing text + structured fields only; no image, patent, copyright or TRO review; platform policies are paraphrased and linked; results are advisory.

## Install the zip

```bash
# macOS / Linux (global OpenCode skills)
unzip listing-compliance-1.0.1.zip \
  -d ~/.config/opencode/skills/listing-compliance

unzip text-trademark-detection-1.0.2.zip \
  -d ~/.config/opencode/skills/text-trademark-detection

unzip image-trademark-detection-0.1.1.zip \
  -d ~/.config/opencode/skills/image-trademark-detection
```

```powershell
# Windows PowerShell
Expand-Archive .\listing-compliance-1.0.1.zip `
  -DestinationPath "$env:USERPROFILE\.config\opencode\skills\listing-compliance"
```

After installing, the folder must look like:

```text
~/.config/opencode/skills/listing-compliance/
├── SKILL.md
├── references/
├── examples/
└── scripts/
```

Then ask the agent to use `listing-compliance` or `text-trademark-detection`, or
run the scripts directly from the repo:

```bash
python skills/listing-compliance/scripts/review.py \
  --market US-Amazon --file skills/listing-compliance/examples/trademark_high.json --pretty

python skills/text-trademark-detection/scripts/detect.py \
  detect --title "Apple AirPods Pro 2" --regions US --no-live --pretty
```

## Layout

```text
skills/<name>/
├── SKILL.md
├── references/
└── scripts/
```

## Release

```bash
python scripts/package_skill.py --all
python scripts/release_skill.py --all
```

Tag format: `<skill-name>-v<version>`. Versions come from the `version` field in
`SKILL.md`; unversioned skills are packaged as `0.0.0`.


