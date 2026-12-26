# Analysis tools

Small Python helpers used to reverse-engineer the firmware. They take paths as
arguments — **point them at your own unpacked firmware**; no manufacturer
binaries are shipped here. (Comments are in Polish; usage is below.)

Dependencies: `pip install --user PySquashfsImage capstone pyelftools`.
Run untrusted-firmware scripts isolated, e.g. `python -I <tool> ...`.

| Tool | Purpose | Usage |
|------|---------|-------|
| `dump_sqfs.py` | Extract an entire squashfs rootfs to a folder (paths flattened with `__`). | `python dump_sqfs.py rootfs.squashfs out_dir/` |
| `extract.py` | Print/extract files from a squashfs whose path matches a needle. | `python extract.py rootfs.squashfs S08custom_config` |
| `chk2.py` | Quick existence/content check for files inside a squashfs. | `python chk2.py rootfs.squashfs` |
| `strings_grep.py` | ASCII strings (≥4) from any binary, optionally filtered. | `python strings_grep.py downfile.cgi filename path` |
| `disasm2.py` | ARM disassembly (capstone) with `movw/movt` pairs joined and string/import/ASCII annotations. | `python disasm2.py downfile.cgi extract_filename main` |
| `readstr.py` | Resolve C strings at given virtual addresses in an ELF. | `python readstr.py downfile.cgi 0x131b0 0x132d4` |

These reproduce the trail in [../analysis.md](../analysis.md): unpack the
rootfs, locate `/etc/init.d/S08custom_config`, and disassemble the CGI binaries
(`downfile.cgi`, `submition.cgi`, `setprop.cgi`) to understand the upload path
handling.
