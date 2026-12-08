# -*- mode: python ; coding: utf-8 -*-
"""
==================================================================
 Takakou PyInstaller 打包配置
==================================================================
 将 backend/main.py 打包为独立可执行程序。
 打包时自动包含前端静态资源与数据库目录。
 产物输出到 dist/Takakou/ 目录。
==================================================================
"""

import os

block_cipher = None

# 前端资源相对路径
frontend_path = os.path.join('..', 'frontend')

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        # 打包前端静态资源到 frontend 目录
        (frontend_path, 'frontend'),
        # 打包数据库目录（运行时自动创建，此处确保目录存在）
        ('data', 'data'),
    ],
    hiddenimports=[
        # 显式声明隐式依赖
        'uvicorn',
        'uvicorn.logging',
        'uvicorn.loops',
        'uvicorn.loops.auto',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.auto',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.auto',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'fastapi',
        'pydantic',
        'jose',
        'bcrypt',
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
    name='Takakou',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,        # 控制台模式，显示启动日志
    disable_windowed_traceback=False,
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
    name='Takakou',
)