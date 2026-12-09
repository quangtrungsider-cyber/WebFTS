"""Tai cac trang BANG (Tabular / Connecting track / holding / waypoint list) tu eAIP 2026-10-29
cho cac san bay cho truoc, roi chay trich_aip_pdf.py + parse_aip_tables.py tuan tu.
Dung: python -I tai_eaip_bang.py VVBM VVCM ...   (danh muc: aip_inventory.json cung thu muc)"""
import json, os, re, sys, time, subprocess, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
PY = os.path.join(REPO, ".venv", "Scripts", "python.exe")
TOOLS = os.path.join(REPO, "FTS Server", "tools", "airways", "aip_pdf")
DEST = os.path.join(REPO, "PDF AIP", "eAIP_2026-10-29")
G = "https://aim.vatm.vn/images/stories/vnaic.vn/SanPhamDichVu/AIPVietNam/AIP/2026-10-29-AIRAC/graphics/"
KEEP = re.compile(r"tabular|connecting track|holding|waypoint|coding", re.I)
inv = json.load(open(os.path.join(HERE, "aip_inventory.json"), encoding="utf-8"))
sys.stdout.reconfigure(encoding="utf-8")
for icao in sys.argv[1:]:
    d = os.path.join(DEST, icao); os.makedirs(d, exist_ok=True)
    items = [c for c in inv.get(icao, []) if KEEP.search(c["title"])]
    n_ok = 0
    for c in items:
        fn = os.path.join(d, f"{c['page'].replace(' ', '')}_{c['id']}.pdf")
        if os.path.exists(fn) and os.path.getsize(fn) > 1000: n_ok += 1; continue
        try:
            r = urllib.request.urlopen(urllib.request.Request(G + c["id"], headers={"User-Agent": "Mozilla/5.0"}), timeout=60)
            data = r.read()
            if data[:4] != b"%PDF": print(f"  ! {icao} {c['page']} khong phai PDF"); continue
            open(fn, "wb").write(data); n_ok += 1
        except Exception as e:
            print(f"  ! {icao} {c['page']} loi: {e}")
        time.sleep(0.3)
    print(f"{icao}: {n_ok}/{len(items)} trang bang da tai, {sum(os.path.getsize(os.path.join(d,f)) for f in os.listdir(d))//1024} KB")
    for script, arg in (("trich_aip_pdf.py", d), ("parse_aip_tables.py", os.path.join(DEST, "_out", icao))):
        out = subprocess.run([PY, "-I", os.path.join(TOOLS, script), arg], capture_output=True, text=True, encoding="utf-8", errors="replace")
        lines = [l for l in (out.stdout + out.stderr).splitlines() if l.strip() and not l.startswith("  ! ")]
        print("   ", script, "->", lines[-1] if lines else "(khong co output)")
print("ALL_DONE")
