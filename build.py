"""Gera o executável do sistema em que for executado (Windows ou Linux).

    pip install -r requirements-dev.txt
    python build.py

Saída: dist/TreinoTatica/ (pasta com o executável). Um executável gerado num
sistema NÃO funciona no outro: rode este script em cada um.
"""
import os
from pathlib import Path

import PyInstaller.__main__

os.chdir(Path(__file__).parent)
PyInstaller.__main__.run([
    "main.py",
    "--name", "TreinoTatica",
    "--windowed",   # sem janela de terminal
    "--onedir",     # pasta: abre mais rápido e dispara menos falso positivo de antivírus
    "--noconfirm",
    "--clean",
])
