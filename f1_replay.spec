# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('images', 'images'),
        ('resources', 'resources'),
    ],
    hiddenimports=[
        'arcade', 
        'pyglet', 
        'fastf1', 
        'pandas', 
        'matplotlib', 
        'numpy', 
        'questionary',
        'PIL',
        'src.interfaces.launcher'
    ],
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
    [],
    exclude_binaries=True,
    name='f1-race-replay-cli',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='F1 Race Replay CLI',
)

app = BUNDLE(
    coll,
    name='F1 Race Replay.app',
    icon=None,
    bundle_identifier='com.f1racereplay.app',
    info_plist={
        'NSHighResolutionCapable': 'True',
        'LSBackgroundOnly': False,
        'CFBundleName': 'F1 Race Replay',
        'CFBundleDisplayName': 'F1 Race Replay',
        'CFBundleGetInfoString': "F1 Race Replay",
        'CFBundleIdentifier': "com.f1racereplay.app",
        'CFBundleVersion': "0.1.0",
        'CFBundleShortVersionString': "0.1.0",
    },
)
