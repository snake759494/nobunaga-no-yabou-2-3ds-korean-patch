cd "D:/3ds/노부나가의야망2/_work"; export PYTHONUTF8=1
ROM="$(cygpath -w "${1:-../Nobunaga no Yabou 2 (Japan).3ds}")"
powershell -NoProfile -Command "Start-Process -WindowStyle Minimized -FilePath 'tools\azahar\azahar-windows-msvc-2127.0.1\azahar.exe' -ArgumentList '\"$ROM\"'"
sleep 8
python - <<'P'
import ctypes,sys;sys.path.insert(0,'scripts');import emu
u=ctypes.windll.user32
h=emu.find_main();print(h)
u.ShowWindow(h,4)           # 활성화하지 않고 복원
u.SetWindowPos(h,1,0,0,0,0,0x13) # 맨 뒤로
P
