import sys, os
from PySquashfsImage import SquashFsImage

img = sys.argv[1]
out = sys.argv[2]
os.makedirs(out, exist_ok=True)

KEYS = [b"connect.type", b"connect_type", b"suding", b"can not start",
        b"carplay", b"android", b"bt_conn_type", b"link_type", b"setprop",
        b"persist.sys.cp", b"submition", b"adbd"]

files = []
with SquashFsImage.from_file(img) as image:
    for f in image:
        try:
            path = f.path
        except Exception:
            path = getattr(f, "name", "?")
        isfile = False
        try:
            isfile = f.is_file
        except Exception:
            pass
        files.append((path, isfile))
        if not isfile:
            continue
        try:
            data = f.read_bytes()
        except Exception as e:
            continue
        # zapisz interesujace pliki tekstowe/skrypty
        low = path.lower()
        if any(s in low for s in ("/etc/", "/cgi-bin/", ".sh", ".cgi", ".ini", ".conf", "rc.", "init")):
            dst = os.path.join(out, path.lstrip("/").replace("/", "__"))
            try:
                with open(dst, "wb") as w:
                    w.write(data)
            except Exception:
                pass
        # grep po zawartosci
        hits = [k.decode() for k in KEYS if k in data]
        if hits:
            print(f"HIT {path}  size={len(data)}  -> {','.join(sorted(set(hits)))}")

print("=== total files:", len(files))
with open(os.path.join(out, "_filelist.txt"), "w", encoding="utf-8") as w:
    for p, isf in sorted(files):
        w.write(("F " if isf else "D ") + p + "\n")
