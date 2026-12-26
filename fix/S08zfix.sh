#!/bin/sh
# AA mode fix: wymus Android Auto zamiast wymuszonego CarPlay.
# Plik zrodlowany przez rc.final (petla for i in /etc/init.d/S??*; *.sh -> . $i)
# w kolejnosci globa POMIEDZY S08custom_config a S09load_bt_modules,
# wiec ustawia tryb zanim wystartuje sdsdk.
setprop persist.suding.connect.type auto
# Trwale: przestaw box_type w S08 (idempotentne, dziala przy kolejnych bootach).
sed -i 's/box_type=cp/box_type=aa/' /etc/init.d/S08custom_config 2>/dev/null
