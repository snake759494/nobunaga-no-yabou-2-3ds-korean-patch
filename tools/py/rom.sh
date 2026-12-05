set -e
T=tools/3dstool/3dstool.exe
export PYTHONUTF8=1
rm -rf _r; mkdir _r; cp -r exefs _r/exefs; cp _out/exefs/icon.icn _out/exefs/banner.bnr _r/exefs/; cp _out/code.bin _r/exefs/code.bin
[ -d _bak ] || true
cp -r romfs _r/romfs; cp -r _out/romfs/* _r/romfs/
$T -cvtfz exefs _r/exefs.bin --exefs-dir _r/exefs --header exefsheader.bin >/dev/null
$T -cvtf romfs _r/romfs.bin --romfs-dir _r/romfs >/dev/null; rm -rf _r/romfs
$T -cvtf cxi _r/p0.cxi --not-encrypt --header ncchheader.bin --exh _out/exh.bin --plain plain.bin --logo logo.bin --exefs _r/exefs.bin --romfs _r/romfs.bin >/dev/null; rm _r/romfs.bin
$T -cvt017f cci _r/p0.cxi p1.cfa p7.cfa "../Nobunaga no Yabou 2 (Korean).3ds" --header ncsdheader.bin >/dev/null
rm -rf _r; ls -la ..
