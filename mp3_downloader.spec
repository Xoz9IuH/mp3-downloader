# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['onefile.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('source/yt-dlp.exe', '.'),
        ('source/ffmpeg/ffmpeg.exe', '.'),
        ('source/ffmpeg/ffplay.exe', '.'),
        ('source/ffmpeg/ffprobe.exe', '.'),
        ('source/sms.mp3', '.'),
    ],
    hiddenimports=['requests', 'tkinter', 'threading', 'subprocess', 'tempfile', 'shutil', 'zipfile', 'io', 'time'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='MP3_Downloader_Final',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)