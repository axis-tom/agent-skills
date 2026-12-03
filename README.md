# Agent Skills

Reusable agent skills, packaged as `SKILL.md` + `references/` + `scripts/`.
Every skill is validated and zipped by `scripts/package_skill.py`; pushes to
`main` build the zips and attach them to GitHub Releases.

## Skills

### novacomply-listing-compliance

Self-contained listing content-compliance review for the `NovaMart-US` / `NovaMart-EU`
demo markets. Deterministic hard rules, BM25 policy retrieval, constrained LLM
findings, triple evidence verification, and a fixed decision matrix. Returns
`pass` / `block` / `manual_review` with field-level findings, policy quotes, and
fix suggestions.

- Source: [`skills/novacomply-listing-compliance`](skills/novacomply-listing-compliance)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/novacomply-listing-compliance-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/novacomply-listing-compliance-v0.1.0>
- Install: unzip into `.opencode/skills/` (project) or `~/.config/opencode/skills/` (global), keeping `SKILL.md` at the folder root.
- Runtime: self-contained; calls the hosted demo endpoint by default. Set `NOVACOMPLY_API_BASE` to use a local engine.
- Boundary: listing text/attributes only; no image, trademark, patent, copyright or TRO review. The `NovaMart` policy pack is fictional demo data, not legal advice.

### text-trademark-detection

Real-register text trademark screening for e-commerce listings. Extracts
candidate phrases, matches them against a curated USPTO snapshot (plus optional
live USPTO lookups), and returns the matched mark, registration number, holder,
status, Nice classes, match tier and a 0–5 triage score. Honest coverage:
only `US` has text detection; `EM`/`EU` is reported as uncovered.

- Source: [`skills/text-trademark-detection`](skills/text-trademark-detection)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/text-trademark-detection-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/text-trademark-detection-v1.0.1>
- Install: unzip into `.opencode/skills/` (project) or `~/.config/opencode/skills/` (global), keeping `SKILL.md` at the folder root.
- Runtime: the zip contains a thin wrapper that calls the `novacomply` package. Run it from the repo root, or install the package first (`pip install -e .`).
- Boundary: text marks only, US only; not a legal opinion; no result ≠ safe to use.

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

unzip text-trademark-detection-1.0.1.zip \
  -d ~/.config/opencode/skills/text-trademark-detection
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

