cd "D:/3ds/노부나가의야망2/_work"; export PYTHONUTF8=1 PYTHONIOENCODING=utf8
python scripts/build.py >/dev/null; bash scripts/kill.sh; bash scripts/mod.sh; bash scripts/launch.sh >/dev/null
python scripts/rp.py w16 start w6 start w2 start w5 s:a down a w3 s:b a w3 s:c a w3 s:d a w3 s:e a w3 s:f a w3 s:g a w3 s:h 2>&1 | tail -1

