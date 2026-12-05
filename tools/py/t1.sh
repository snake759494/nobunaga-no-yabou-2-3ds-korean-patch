bash scripts/kill.sh; bash scripts/l2.sh "$1"
Y="y w1 up w.4 up w.4 a w1"
python scripts/rp.py w14 start w6 start w3 start w5 s:a6 a w3 a w2 left w.5 a w7 save2 $Y a w2 s:a0 down w1 s:a1 load2 w1 $Y down w.4 down w.4 a w2 s:a2 load2 w1 $Y down w.4 down w.4 down w.4 a w2 s:a3
powershell -NoProfile -c "(Get-Process azahar).Path" | tail -c 20
python scripts/s4.py a0 a1 a2 a3 a6
