import sys
from PySquashfsImage import SquashFsImage
img = sys.argv[1]
needles = sys.argv[2:]
with SquashFsImage.from_file(img) as im:
    for f in im:
        try:
            if not f.is_file:
                continue
            p = f.path
        except Exception:
            continue
        if any(n in p for n in needles):
            print("\n===== %s =====" % p)
            try:
                print(f.read_bytes().decode("latin1"))
            except Exception as e:
                print("ERR", e)
