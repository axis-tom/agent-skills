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
