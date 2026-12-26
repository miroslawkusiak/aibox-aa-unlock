# Reverse-engineering notes

How the fix was found, start to finish. Target: an `aibox-bt-*` 2-in-1 dongle,
SoC Allwinner V851s, Tina Linux, `custom=beisaileC`,
`system_version=202508212046C`. Car: VW Golf 8 (MIB, Panasonic head unit,
`Volkswagen AG / VW380/0EU_K`). Phone: OnePlus 12 (Android).

## 1. Symptom and the smoking gun

In the car only the CarPlay icon appears; Android Auto hangs on "Connecting…"
and restarts every ~12 s. Phone logcat shows `WPP_CONNECTION_FIRST_MESSAGE_TIMEOUT`
(the Wi-Fi Projection handshake never receives the dongle's first message).

The dongle's own log (web panel → `/cgi-bin/minizip.cgi`, file `sdDongle_*.log`)
is explicit on every attempt:

```
##sd bt event:AA                 <- phone announces Android Auto
mConnectedFlag:1 mPhoneType:0
persist.suding.connect.type is set carplay, so auto can not start
```

So the dongle recognises the Android phone but refuses AA because the property
`persist.suding.connect.type` is `carplay`. It then keeps impersonating an
iPhone (iAP2 / MFi "Fake iPhone") toward the head unit, and never sends the WPP
first message on RFCOMM channel 7 — hence the phone-side timeout.

## 2. Why a factory reset doesn't fix it

Firmware was pulled from the manufacturer's OTA server and unpacked (SWUpdate
`.swu` → cpio → `tar` → squashfs rootfs). In `/etc/init.d/S08custom_config`:

```sh
box_type=cp
...
elif [ $box_type == "cp" ]; then
    setprop persist.suding.connect.type carplay
elif [ $box_type == "aa" ]; then
    setprop persist.suding.connect.type auto
```

`box_type` is hard-coded to `cp`, so `carplay` is reasserted on **every** boot.
A factory reset wipes properties and `sd.db`, but not this script — the mode
comes right back.

## 3. Filesystem & what's writable

- rootfs = **squashfs** (gzip, read-only) with an **overlay** (`rootfs_data`,
  jffs2, read-write). So `/etc` is effectively writable: a new file lands in the
  jffs2 upper layer and persists across reboots.
- `/mnt/UDISK` = jffs2 read-write (logs, `sd.db`).

## 4. Vectors that do NOT work on this build

- **`setprop.cgi`** — uses `__system_property_set` but only accepts a fixed key
  whitelist (`wifi_channel`, `delayTimer`, `showui`, `car_gps`, `is_activate`,
  `ledmode`, `audio_delay`, `autoDisplay`). It cannot set `connect.type`.
- **`submition.cgi` command injection** — the known
  `nisargjhaveri/WirelessAndroidAutoDongle#213` trick
  (`file_path=;adbd`) relies on `system()` passing the value through a shell.
  On this `C` build the parameter reaches `swupdate_cmd.sh` as a plain argument,
  not via `sh -c`, so `;`, backticks and `$()` are inert (confirmed with timing
  tests: a `;`-payload returns immediately instead of hanging in swupdate).
- **ADB** — the firmware *can* expose it (`/etc/S50usb`: `setusbconfig adb; adbd`,
  gadget `18d1:D002`), but by default USB is in CarPlay mode impersonating an
  iPhone (`05ac:12a8`), so adbd isn't up and there's no trigger to flip it.
- **Reflashing** a modified image via the panel works but a full upgrade reboots
  and rewrites partitions — a power loss mid-write bricks the box. Rejected.

## 5. The working vector: path traversal in `downfile.cgi`

`downfile.cgi` is the OTA chunk-upload endpoint. It builds the output path as
`path_from_config + filename_from_multipart`, where `path` is
`/mnt/UDISK/swupdate/` (from `config.conf`). Its `extract_filename` does **not**
strip `..` and does not take a basename, so the multipart `filename` can climb
out of the upload directory.

Multipart details (field `chunk`), with flags encoded in the filename suffix:

- `NAME.0` → `FLAG_START` (calls `delete_files` on the upload dir),
- `NAME.1` → a middle chunk,
- `NAME:<md5hex>.2` → `FLAG_END`: writes the chunk, then re-reads the file and
  checks its md5 against `<md5hex>`; prints `file check success` on match.

`fopen` mode is `ab` (append). For a **new** filename, append == create, so a
single `.2` chunk writes a clean file whose md5 you control.

Confirmed non-destructively first by writing a marker file to
`/mnt/UDISK/log/` via `filename="../log/claude_test:<md5>.2"` and reading it back
(`write data------success`, `file check success`). The CGI runs as root.

## 6. Boot sequence — placing the fix

`rcS` → `rc_final` → `/etc/init.d/rc.final`, which is a loop:

```sh
for i in /etc/init.d/S??* ; do
  case "$i" in
    *.sh) (set start; . $i) ;;   # sourced in a subshell (no +x needed)
    *)    $i start ;;
  esac
done
```

Files are sourced in **glob (sorted) order**. A name of the form
`S08zz<epoch>.sh` sorts after `S08custom_config` and `S08dev` (`c` < `d` < `z`)
and before `S09…`, so it runs just after the mode is forced to `carplay` and
just before `S09load_bt_modules` starts the projection daemon (`sdsdk`). The
newest file (largest epoch) is sourced last and therefore wins.

The uploaded script:

```sh
setprop persist.suding.connect.type auto
sed -i 's/box_type=[a-z][a-z]*/box_type=aa/' /etc/init.d/S08custom_config 2>/dev/null
```

Traversal filename: `../../../etc/init.d/S08zz<epoch>.sh:<md5>.2`
(`/mnt/UDISK/swupdate/` + `../../../` = `/`).

## 7. Reversibility

`downfile.cgi` only appends/creates and can't delete outside its upload dir, so
the boot file can't be cleanly removed through the panel. Mode switching is done
by always uploading a **new** `S08zz<epoch>.sh` — the latest timestamp wins, so
auto↔carplay is unlimited. A few harmless `S08zz*.sh` files accumulate.

## 8. Verification

After uploading and power-cycling, the dongle's USB identity flips from
`VID_05AC` (Apple/iPhone, CarPlay) to `VID_18D1 PID_4EE1` (Google/Android), and
wireless Android Auto connects in the car. Done.

## Tools

See [tools/](tools/) — small Python helpers used during the analysis
(squashfs extraction, string/relocation-aware ARM disassembly, etc.). They need
no manufacturer binaries checked in; point them at your own unpacked firmware.
