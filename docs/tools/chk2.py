import sys
from PySquashfsImage import SquashFsImage
img = sys.argv[1]
hooks = ["rc.final", "rc.preboot", "rc.log", "rc.modules", "rc.local", "load_script.conf"]
found = {}
initd = []
with SquashFsImage.from_file(img) as im:
    for f in im:
        try:
            p = f.path
        except Exception:
            continue
        if "/etc/init.d/" in p:
            initd.append(p)
        for h in hooks:
            if p.endswith("/" + h):
                found[h] = (p, f.read_bytes().decode("latin1") if f.is_file else "<dir>")
print("=== /etc/init.d zawartosc ===")
for p in sorted(initd):
    print(" ", p)
print("\n=== hooki ===")
for h in hooks:
    if h in found:
        print("\n--- %s ISTNIEJE (%s) ---" % (h, found[h][0]))
        print(found[h][1][:800])
    else:
        print("\n%s -> BRAK (mozna utworzyc czysto)" % h)
