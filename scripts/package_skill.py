#!/usr/bin/env python3
"""Validate and package one or more NovaComply agent skills.

Each produced zip has SKILL.md at its root, matching the layout used by
skill marketplaces (SKILL.md + references/ + scripts/).

    python scripts/package_skill.py
    python scripts/package_skill.py --all
    python scripts/package_skill.py --skill listing-compliance
    python scripts/package_skill.py --all --output-dir dist
"""

from __future__ import annotations

import argparse
import py_compile
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / "skills"
DEFAULT_SKILL = "listing-compliance"
SKILL_DIR = SKILLS_DIR / DEFAULT_SKILL
REQUIRED = ["SKILL.md"]
EXCLUDED_DIRS = {
    "__pycache__",
    ".pytest_cache",
    ".git",
    "novacomply",
    "dist",
    "tests",
}
EXCLUDED_SUFFIXES = {".pyc", ".pyo"}


def _frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        raise SystemExit("SKILL.md 缺少 YAML frontmatter")
    fields: dict[str, str] = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            fields[key.strip()] = value.strip()
    return fields


def discover_skills() -> list[Path]:
    return sorted(path.parent for path in SKILLS_DIR.glob("*/SKILL.md"))


def validate(skill_dir: Path = SKILL_DIR) -> dict[str, str]:
    skill_dir = Path(skill_dir)
    if not skill_dir.is_dir():
        raise SystemExit(f"skill 目录不存在：{skill_dir}")
    missing = [name for name in REQUIRED if not (skill_dir / name).is_file()]
    if missing:
        raise SystemExit(f"{skill_dir.name} 缺少文件：{', '.join(missing)}")

    meta = _frontmatter((skill_dir / "SKILL.md").read_text(encoding="utf-8"))
    name = meta.get("name", "")
    if name != skill_dir.name:
        raise SystemExit(
            f"frontmatter name={name!r} 与目录名 {skill_dir.name!r} 不一致"
        )
    if not re.fullmatch(r"[a-z0-9-]+", name):
        raise SystemExit(f"skill name 只能包含小写字母、数字和连字符：{name!r}")
    if not meta.get("description"):
        raise SystemExit("frontmatter 缺少 description")

    for script in (skill_dir / "scripts").glob("*.py"):
        try:
            py_compile.compile(str(script), doraise=True)
        except py_compile.PyCompileError as exc:
            raise SystemExit(f"脚本编译失败：{script}\n{exc}") from exc
    return meta

def build(output: Path | None = None, skill_dir: Path = SKILL_DIR) -> Path:
    skill_dir = Path(skill_dir)
    meta = validate(skill_dir)
    version = meta.get("version") or "0.0.0"
    output = output or ROOT / "dist" / f"{skill_dir.name}-{version}.zip"
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()

    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(skill_dir.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(skill_dir)
            if any(part in EXCLUDED_DIRS for part in relative.parts):
                continue
            if path.suffix in EXCLUDED_SUFFIXES:
                continue
            archive.write(path, relative.as_posix())

    with zipfile.ZipFile(output) as archive:
        names = archive.namelist()
        if "SKILL.md" not in names:
            raise SystemExit("打包结果缺少根目录 SKILL.md")
        bad = [name for name in names if name.startswith("/") or ".." in Path(name).parts]
        if bad:
            raise SystemExit(f"打包路径异常：{bad}")
    return output


def _selected(args: argparse.Namespace) -> list[Path]:
    if args.skill_dir:
        return [Path(value) for value in args.skill_dir]
    if args.all:
        skills = discover_skills()
        if not skills:
            raise SystemExit("skills/ 下没有找到 SKILL.md")
        return skills
    if args.skill:
        return [SKILLS_DIR / name for name in args.skill]
    return [SKILL_DIR]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate and zip agent skills.")
    parser.add_argument("--all", action="store_true", help="Package every skills/*/SKILL.md")
    parser.add_argument(
        "--skill",
        action="append",
        default=[],
        help="Skill directory name; repeatable",
    )
    parser.add_argument(
        "--skill-dir",
        action="append",
        default=[],
        help="Skill directory path; repeatable (works outside skills/)",
    )
    parser.add_argument("--output-dir", type=Path, help="Directory for the zips")
    parser.add_argument("--output", type=Path, help="Exact output path (single skill only)")
    args = parser.parse_args(argv)
    try:
        targets = _selected(args)
        if args.output and len(targets) != 1:
            raise SystemExit("--output 只能与单个 skill 一起使用")
        for skill_dir in targets:
            output = args.output
            if output is None and args.output_dir:
                version = validate(skill_dir).get("version") or "0.0.0"
                output = args.output_dir / f"{skill_dir.name}-{version}.zip"
            path = build(output, skill_dir)
            print(f"Skill package: {path} ({path.stat().st_size} bytes)")
        return 0
    except SystemExit as exc:
        print(f"打包失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
