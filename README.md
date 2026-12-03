# Agent Skills

Reusable agent skills, packaged as `SKILL.md` + `references/` + `scripts/`.
Every skill is validated and zipped by `scripts/package_skill.py`; pushes to
`main` build the zips and attach them to GitHub Releases.

## Skills

### novacomply-listing-compliance

Listing content-compliance review: deterministic hard rules, BM25 policy
retrieval, constrained LLM findings, triple evidence verification, and a fixed
decision matrix. Returns `pass` / `block` / `manual_review` plus field-level
findings, policy quotes, and fix suggestions. Supports single listings and
batch CSV/Excel/JSONL across the `NovaMart-US` / `NovaMart-EU` demo markets.

- Source: [`skills/novacomply-listing-compliance`](skills/novacomply-listing-compliance)
- Cloudflare latest: <https://novacomply.mira-wlyl5698.workers.dev/skills/novacomply-listing-compliance-latest.zip>
- GitHub release: <https://github.com/axis-tom/agent-skills/releases/tag/novacomply-listing-compliance-v0.1.0>
- Skill index: <https://novacomply.mira-wlyl5698.workers.dev/skills/index.json>
- Install: unzip into `.opencode/skills/` (project) or `~/.config/opencode/skills/` (global), keeping `SKILL.md` at the folder root.
- Boundary: listing text/attributes only. It does **not** perform image, trademark, patent, copyright, or TRO searches, and the built-in `NovaMart` policy pack is fictional demo data, not legal advice.

### Install the zip

```bash
# macOS / Linux (global OpenCode skills)
unzip novacomply-listing-compliance-0.1.0.zip \
  -d ~/.config/opencode/skills/novacomply-listing-compliance
```

```powershell
# Windows PowerShell
Expand-Archive .\novacomply-listing-compliance-0.1.0.zip `
  -DestinationPath "$env:USERPROFILE\.config\opencode\skills\novacomply-listing-compliance"
```

After installing, the folder must look like:

```text
~/.config/opencode/skills/novacomply-listing-compliance/
├── SKILL.md
├── references/
└── scripts/
```

Then ask the agent to use `novacomply-listing-compliance`, or run the scripts directly:

```bash
python scripts/review_listing.py --input listing.json
python scripts/batch_review.py catalog.xlsx --market NovaMart-US
python scripts/search_policy.py "lifetime warranty"
```

The scripts call the hosted demo endpoint by default. For a local engine, set
`NOVACOMPLY_API_BASE=http://127.0.0.1:8000`.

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
```

Tag format: `<skill-name>-v<version>`. Versions come from the `version` field in
`SKILL.md`; unversioned skills are packaged as `0.0.0`.
