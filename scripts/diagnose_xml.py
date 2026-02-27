#!/usr/bin/env python3
"""Diagnostic: show actual XML structure around paragraph headings."""
import io
import re
import tarfile
import requests
from xml.etree import ElementTree as ET


def tag_name(elem) -> str:
    t = elem.tag
    return t.split("}")[-1] if "}" in t else t


def extract_text(element) -> str:
    parts = []
    if element.text:
        parts.append(element.text)
    for child in element:
        parts.append(extract_text(child))
        if child.tail:
            parts.append(child.tail)
    return "".join(parts)


print("Laster ned gjeldende-lover.tar.bz2...")
r = requests.get(
    "https://api.lovdata.no/v1/publicData/get/gjeldende-lover.tar.bz2",
    timeout=120,
)
print(f"Lastet ned {len(r.content) / 1024 / 1024:.1f} MB")

tf = tarfile.open(fileobj=io.BytesIO(r.content), mode="r:bz2")
for m in tf.getmembers():
    if "20080627-071" in m.name:
        xml_bytes = tf.extractfile(m).read()
        xml_str = xml_bytes.decode("utf-8", errors="replace")
        print(f"Total: {len(xml_bytes)} bytes")

        # 1. Show raw XML around "§ 1-7" occurrences
        print("\n=== RAW XML around '§ 1-7' ===")
        for match in re.finditer(r"§ 1-7", xml_str):
            pos = match.start()
            snippet = xml_str[max(0, pos - 200):pos + 500]
            print(f"\n--- Position {pos} ---")
            print(snippet)
            print("---")

        # 2. Show raw XML around the error position (column 29570)
        print(f"\n=== RAW XML around position 29570 ===")
        print(xml_str[29400:29700])

        # 3. Parse and examine heading elements
        print("\n=== PARSED: First 5 heading elements with '§' ===")
        root = ET.fromstring(xml_bytes)

        # Build parent map
        parent_map = {child: parent for parent in root.iter() for child in parent}

        count = 0
        for elem in root.iter():
            tn = tag_name(elem)
            if tn not in ("h2", "h3", "h4", "h5", "h6"):
                continue
            text = re.sub(r"\s+", " ", extract_text(elem)).strip()
            if "§" not in text:
                continue

            count += 1
            if count > 5:
                break

            print(f"\n  Heading: <{tn}> = {text[:80]}")

            # Show parent
            parent = parent_map.get(elem)
            if parent is not None:
                p_tn = tag_name(parent)
                p_id = parent.get("id", "")
                p_cls = parent.get("class", "")
                print(f"  Parent: <{p_tn} id='{p_id}' class='{p_cls}'>")

                # Show all direct children of parent
                print(f"  Children of parent ({len(list(parent))} total):")
                for i, child in enumerate(parent):
                    c_tn = tag_name(child)
                    c_cls = child.get("class", "")
                    c_text = re.sub(r"\s+", " ", extract_text(child)).strip()[:80]
                    is_heading = " <-- THIS HEADING" if child is elem else ""
                    print(f"    [{i}] <{c_tn} class='{c_cls}'> {c_text}{is_heading}")
                    if i >= 15:
                        print(f"    ... ({len(list(parent)) - i - 1} more)")
                        break
            else:
                print("  Parent: NOT FOUND")

        print(f"\n=== Total headings with '§': {count} ===")
        break
