#!/usr/bin/env python3
"""Fill in missing reference fields in PBL _index.yaml.

Infers references from file IDs:
  - "24_797" -> "24/797"
  - "15_3058-22" -> "15/3058-22"
  - Special cases handled individually
"""

import re
import yaml


INDEX_PATH = "tolkningsuttalelser/pbl/_index.yaml"


def infer_reference(file_id: str) -> str:
    """Infer reference string from file ID."""
    fid = str(file_id)

    # Special cases
    if fid == "201011320EOTKH_GUH":
        return "201011320"
    if fid.startswith("id"):
        return ""  # regjeringen.no IDs, no reference number

    # Standard pattern: YY_NNNN or YY_NNNN-N
    parts = fid.split("_", 1)
    if len(parts) == 2 and parts[0].isdigit():
        return f"{parts[0]}/{parts[1]}"

    return ""


def main():
    with open(INDEX_PATH, "r", encoding="utf-8") as f:
        raw = f.read()
        idx = yaml.safe_load(raw)

    files = idx.get("files", {})
    fixed = 0

    for file_id, file_info in files.items():
        ref = file_info.get("reference", "")
        if not ref:
            inferred = infer_reference(file_id)
            if inferred:
                file_info["reference"] = inferred
                fixed += 1
                print(f"  {file_id} -> {inferred}")

    if fixed > 0:
        with open(INDEX_PATH, "w", encoding="utf-8") as f:
            yaml.dump(idx, f, default_flow_style=False, allow_unicode=True,
                      sort_keys=False, width=120)
        print(f"\nFixed {fixed} missing references")
    else:
        print("No missing references to fix")


if __name__ == "__main__":
    main()
