# -*- mode: python ; coding: utf-8 -*-
# Gera o executável:  pyinstaller YoutubeDownload.spec
# O resultado fica em dist\YoutubeDownload.exe

import deno
import imageio_ffmpeg
from PyInstaller.utils.hooks import collect_all

# Scripts JavaScript que o yt-dlp usa (junto com o Deno) para decifrar o YouTube
ejs_datas, ejs_binaries, ejs_hidden = collect_all('yt_dlp_ejs')

a = Analysis(
    ['YoutubeDownload.py'],
    pathex=[],
    # ffmpeg (junta vídeo + áudio) e deno (runtime JS) vão embutidos na pasta bin/
    binaries=[
        (imageio_ffmpeg.get_ffmpeg_exe(), 'bin'),
        (deno.find_deno_bin(), 'bin'),
    ] + ejs_binaries,
    datas=[
        ('assets/yt.png', 'assets'),
        ('YouCa.ico', '.'),
    ] + ejs_datas,
    hiddenimports=ejs_hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    # Já embutidos em bin/ acima; evita incluir o ffmpeg duas vezes
    excludes=['imageio_ffmpeg', 'deno'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='YoutubeDownload',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['YouCa.ico'],
)
