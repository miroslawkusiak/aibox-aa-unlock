import sys
from elftools.elf.elffile import ELFFile
path = sys.argv[1]
addrs = [int(a, 16) for a in sys.argv[2:]]
elf = ELFFile(open(path, "rb"))
secs = []
for s in elf.iter_sections():
    if s["sh_flags"] & 0x2 and s["sh_type"] == "SHT_PROGBITS":
        secs.append((s["sh_addr"], s["sh_addr"] + s["sh_size"], s.data()))
def rd(a):
    for lo, hi, data in secs:
        if lo <= a < hi:
            b = data[a-lo:]
            n = b.find(b"\x00")
            return b[:n].decode("latin1") if n >= 0 else b.decode("latin1")
    return "<not found>"
for a in addrs:
    print("0x%x = %r" % (a, rd(a)))
