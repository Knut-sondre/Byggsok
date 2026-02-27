#!/usr/bin/env python3
"""Quick diagnostic: show XML structure of Lovdata PBL file."""
import io
import tarfile
import requests
from xml.etree import ElementTree as ET

print("Laster ned gjeldende-lover.tar.bz2 (5-6 MB)...")
r = requests.get(
    "https://api.lovdata.no/v1/publicData/get/gjeldende-lover.tar.bz2",
    timeout=120,
)
print(f"Lastet ned {len(r.content) / 1024 / 1024:.1f} MB")

tf = tarfile.open(fileobj=io.BytesIO(r.content), mode="r:bz2")
for m in tf.getmembers():
    if "20080627-071" in m.name:
        x = tf.extractfile(m).read()

        # Save raw XML for inspection
        with open("lovdata_cache/pbl_raw.xml", "wb") as f:
            f.write(x[:30000])
        print(f"Lagret foerste 30KB i lovdata_cache/pbl_raw.xml")
        print(f"Total filstorrelse: {len(x)} bytes")
        print()

        # Parse and show structure
        root = ET.fromstring(x)
        count = 0
        for e in root.iter():
            if count > 120:
                print("  ... (avkortet)")
                break
            t = e.tag.split("}")[-1] if "}" in e.tag else e.tag
            txt = (e.text or "").strip()[:60]
            a = dict(e.attrib)
            id_ = a.get("id", "")
            cls = a.get("class", "")
            info = ""
            if id_:
                info += f" id={id_}"
            if cls:
                info += f" class={cls}"
            if txt:
                info += f'  "{txt}"'
            print(f"  <{t}{info}>")
            count += 1
        break
