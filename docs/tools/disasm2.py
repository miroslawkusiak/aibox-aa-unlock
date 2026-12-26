import sys
from elftools.elf.elffile import ELFFile
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB

path = sys.argv[1]
targets = sys.argv[2:] or ["main"]
f = open(path, "rb")
elf = ELFFile(f)

# mapa adres->string z wszystkich sekcji z danymi
strings = {}
for sec in elf.iter_sections():
    if sec["sh_type"] in ("SHT_PROGBITS",) and sec["sh_flags"] & 0x2:  # ALLOC
        addr = sec["sh_addr"]
        data = sec.data()
        i = 0
        while i < len(data):
            j = i
            while j < len(data) and 0x20 <= data[j] < 0x7f:
                j += 1
            if j - i >= 3:
                strings[addr + i] = data[i:j].decode("latin1")
                i = j
            else:
                i += 1

# PLT / imports: mapuj adres->nazwa z relokacji
plt = {}
for sec in elf.iter_sections():
    if sec.name in (".rel.plt", ".rela.plt"):
        symtab = elf.get_section(sec["sh_link"])
        # .plt stub addresses: brak prostego mapowania; uzyj dynsym via got
# prostsze: symbole funkcji lokalnych
funcs = {}
symtab = elf.get_section_by_name(".symtab")
if symtab:
    for s in symtab.iter_symbols():
        if s["st_value"]:
            funcs[s["st_value"] & ~1] = (s.name, s["st_value"] & 1, s["st_info"]["type"])

# nazwy dla adresow bl (lokalne + jakiekolwiek symbole)
def sym_at(addr):
    a = addr & ~1
    if a in funcs:
        return funcs[a][0]
    return None

text = elf.get_section_by_name(".text")
taddr = text["sh_addr"]; tdata = text.data()

def dis(start, size, thumb):
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    off = start - taddr
    return list(md.disasm(tdata[off:off+size], start))

faddrs = sorted(k for k,v in funcs.items() if v[2]=="STT_FUNC")
for tname in targets:
    cand = [(a,v) for a,v in funcs.items() if tname == v[0]]
    if not cand:
        cand = [(a,v) for a,v in funcs.items() if tname in v[0] and v[2]=="STT_FUNC"]
    for a,v in cand[:1]:
        name,thumb,_ = v
        idx = faddrs.index(a) if a in faddrs else -1
        end = faddrs[idx+1] if 0<=idx and idx+1<len(faddrs) else a+2000
        size = min(end-a, 4000)
        print("\n==== %s @0x%x thumb=%d ====" % (name,a,thumb))
        regs = {}
        for ins in dis(a,size,thumb):
            m,ops = ins.mnemonic, ins.op_str
            ann = ""
            # sledz movw/movt do rejestrow
            if m == "movw":
                r,imm = ops.split(", ")
                regs[r] = int(imm.replace("#",""),16) & 0xffff
            elif m == "movt":
                r,imm = ops.split(", ")
                regs[r] = (regs.get(r,0) & 0xffff) | ((int(imm.replace("#",""),16)&0xffff)<<16)
                if regs[r] in strings:
                    ann = '  ; "%s"' % strings[regs[r]]
            # bl -> nazwa
            if m in ("bl","blx"):
                try:
                    tgt=int(ops.replace("#",""),16)
                    nm=sym_at(tgt)
                    if nm: ann="  ; -> %s"%nm
                    else: ann="  ; -> sub_%x"%tgt
                except: pass
            # cmp z ASCII
            if m.startswith("cmp") and "#" in ops:
                try:
                    val=int(ops.split("#")[1],0)
                    if 0x20<=val<0x7f: ann="  ; '%s'(0x%x)"%(chr(val),val)
                except: pass
            # ldr literal annotacja
            for tok in ops.replace(","," ").replace("["," ").replace("]"," ").replace("#"," ").split():
                try:
                    vv=int(tok,16) if tok.startswith("0x") else None
                except: vv=None
                if vv and vv in strings and not ann:
                    ann='  ; "%s"'%strings[vv]
            print("  %08x %-7s %s%s"%(ins.address,m,ops,ann))
