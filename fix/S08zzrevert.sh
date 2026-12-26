#!/bin/sh
# aibox-aa-unlock: revert to CarPlay (manual method).
#
# Upload this via the same downfile.cgi path traversal, under a name that
# sorts AFTER any existing S08zfix.sh / S08zz* so it runs last and wins:
#
#   filename="../../../etc/init.d/S08zzrevert.sh:<md5>.2"
#
# (Or just run: scripts/apply.sh --mode carplay  /  scripts/apply.ps1 -Mode carplay)
setprop persist.suding.connect.type carplay
sed -i 's/box_type=[a-z][a-z]*/box_type=cp/' /etc/init.d/S08custom_config 2>/dev/null
