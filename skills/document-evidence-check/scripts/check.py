#!/usr/bin/env python
"""Requirements, verification and synthetic fixture generation for documents.

Examples:
    python skills/document-evidence-check/scripts/check.py \
        --sku data/schemas/standard_sku.hybrid.example.json --requirements --pretty

    python skills/document-evidence-check/scripts/check.py \
        --sku data/schemas/standard_sku.hybrid.example.json --verify --pretty

    python skills/document-evidence-check/scripts/check.py \
        --sku data/schemas/standard_sku.hybrid.example.json \
        --generate --out data/audit/synthetic_documents --variant mixed --pretty
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(os.environ.get("NOVACOMPLY_ROOT", Path(__file__).resolve().parents[3]))
if (ROOT / "src").is_dir():
    sys.path.insert(0, str(ROOT / "src"))

from novacomply.documents import (  # noqa: E402
    RequirementCatalog,
    generate_document,
    verify_sku,
    write_document,
)


def _sku(path: Path) -> dict:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "standard_sku" in payload:
        return payload["standard_sku"]
    return payload


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sku", required=True, type=Path)
    parser.add_argument("--requirements", action="store_true")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--generate", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--variant",
        default="mixed",
        choices=[
            "pass",
            "expired",
            "wrong_model",
            "unqualified_issuer",
            "inconsistent",
            "missing_sections",
            "mixed",
        ],
    )
    parser.add_argument("--pretty", action="store_true")
    args = parser.parse_args(argv)

    sku = _sku(args.sku)
    catalog = RequirementCatalog.from_path()
    requirements = catalog.for_sku(sku)
    indent = 2 if args.pretty else None
    result: dict = {"sku_id": sku.get("sku_id"), "requirements": []}

    if args.requirements or not (args.verify or args.generate):
        result["requirements"] = [
            {
                "id": item.id,
                "label": item.label,
                "document_types": item.document_types,
                "issuer_class": item.issuer_class,
                "trigger": item.trigger,
                "required_fields": item.required_fields,
                "required_sections": item.required_sections,
                "max_age_days": item.max_age_days,
                "template_available": item.template_available,
            }
            for item in requirements
        ]

    if args.verify:
        report = verify_sku(sku, requirements)
        result["verification"] = report.model_dump(mode="json")

    if args.generate:
        if args.out is None:
            parser.error("--generate requires --out")
        generated = []
        for index, requirement in enumerate(requirements):
            variant = args.variant
            if variant == "mixed":
                variant = ["pass", "expired", "wrong_model", "unqualified_issuer"][
                    index % 4
                ]
            document = generate_document(requirement, sku, variant=variant)
            path = write_document(document, args.out)
            generated.append(
                {
                    "requirement_id": requirement.id,
                    "document_id": document.doc_id,
                    "status": document.verification.status.value
                    if document.verification
                    else None,
                    "path": str(path),
                    "watermark": "SYNTHETIC TEST FIXTURE — NOT A REAL CERTIFICATE",
                }
            )
        result["generated"] = generated

    print(json.dumps(result, ensure_ascii=False, indent=indent))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
