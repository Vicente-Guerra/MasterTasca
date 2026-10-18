# -*- mode: python ; coding: utf-8 -*-
"""
Especificación OneFile para PyInstaller (Genera un único archivo TascaMaster.exe portable)
"""
from PyInstaller.utils.hooks import collect_data_files

block_cipher = None

datas = [
    ('assets', 'assets'),
]
datas += collect_data_files('ttkbootstrap')

a = Analysis(
    ['main.py'],
    pathex=['.'],
    binaries=[],
    datas=datas,
    hiddenimports=[
        'PIL',
        'PIL.Image',
        'PIL.ImageDraw',
        'PIL.ImageFont',
        'PIL.ImageTk',
        'PIL._tkinter_finder',
        'openpyxl',
        'openpyxl.styles',
        'openpyxl.utils',
        'ttkbootstrap',
        'ttkbootstrap.style',
        'ttkbootstrap.themes',
        'ttkbootstrap.constants',
        'sqlite3',
        'urllib.request',
        'json',
        'ctypes',
        'services.settings_service',
        'ui.views.settings_view',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['unittest', 'pytest'],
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
    a.zipfiles,
    a.datas,
    [],
    name='TascaMaster',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Sin consola de terminal
    icon='assets/logo.ico',  # Icono del ejecutable en Windows
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
