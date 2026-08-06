import json, sys
nb = json.load(open(sys.argv[1], encoding="utf-8"))
want = sys.argv[2] if len(sys.argv) > 2 else ""
for i, c in enumerate(nb.get("cells", [])):
    if c.get("cell_type") != "code":
        continue
    src = "".join(c.get("source", []))
    if not src.strip():
        continue
    if want and want.lower() not in src.lower():
        continue
    print(f"\n# ===================== CELL {i} =====================")
    print(src)
