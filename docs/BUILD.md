# 재빌드

## 준비물

- Python 3.11 이상, `pip install pillow numpy numba keystone-engine capstone`
- Git for Windows의 bash
- [3dstool](https://github.com/dnasdw/3dstool)의 `3dstool.exe` (`tools/3dstool/`에 둡니다)
- 원본 일본판 `.3ds`. MD5가 README 표의 값이어야 합니다.
- 글꼴(`docs/FONT_CREDITS.md`)

## 폴더 배치

```
상위 폴더/
  Nobunaga no Yabou 2 (Japan).3ds
  NanumSquareNeo-*.ttf, SeoulHangang*.ttf
  저장소/
  _work/
    scripts/ (= tools/py)
    tr/out/  (= text의 b*, c*, d*)
    tr/      (= text의 나머지)
```

`go.sh`, `launch.sh`, `l2.sh`, `mod.sh`는 에뮬레이터 시험용이며, 안의 절대 경로는 자기 환경에 맞게 고칩니다.

## 순서 (`_work`에서, `PYTHONUTF8=1`)

```bash
mkdir -p scripts tr/out _view _out/exefs
cp ../저장소/tools/py/* scripts/
cp ../저장소/text/[bcd][0-9]*.txt tr/out/
cp ../저장소/text/{fix_c,fix_m,extra,sce}.txt tr/
T=tools/3dstool/3dstool.exe
# 1) 원본 풀기
$T -xvt017f cci p0.cxi p1.cfa p7.cfa "../Nobunaga no Yabou 2 (Japan).3ds" --header ncsdheader.bin
$T -xvtf cxi p0.cxi --header ncchheader.bin --exh exh.bin --plain plain.bin --exefs exefs.bin --romfs romfs.bin
$T -xvtf romfs romfs.bin --romfs-dir romfs
$T -xvtf exefs exefs.bin --exefs-dir exefs --header exefsheader.bin
$T -uvf exefs/code.bin --compress-type blz --compress-out code_dec.bin
# 2) 대조표와 사전 되살리기
python scripts/names.py
python scripts/restore.py ../저장소/text/dict
# 3) 빌드
python scripts/build.py           # 글자
python scripts/imgs.py            # 그림 글자, 동영상 자막
bash scripts/rom.sh               # → ../Nobunaga no Yabou 2 (Korean).3ds
```

## 배포 파일 만들기

```bash
xdelta3 -e -0 -S none -B 536870912 -s "Nobunaga no Yabou 2 (Japan).3ds" "Nobunaga no Yabou 2 (Korean).3ds" NobunagaNoYabou2_3DS_KO_v1.1.xdelta
```
