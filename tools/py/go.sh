# 빌드 후 실행: go.sh [1=TRACE]
[ "$1" ] && export TRACE=1
bash scripts/kill.sh; python scripts/build.py | tail -2 && bash scripts/rom.sh >/dev/null 2>&1; bash scripts/l2.sh "../Nobunaga no Yabou 2 (Korean).3ds"
