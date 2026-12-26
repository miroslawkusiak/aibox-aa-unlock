import sys, re
path = sys.argv[1]
want = [s.lower() for s in sys.argv[2:]] if len(sys.argv) > 2 else None
data = open(path, "rb").read()
# wyciagnij ciagi ASCII >=4
for m in re.finditer(rb"[\x20-\x7e]{4,}", data):
    s = m.group().decode("latin1")
    if want is None or any(w in s.lower() for w in want):
        print(s)
