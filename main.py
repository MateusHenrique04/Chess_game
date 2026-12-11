import sys
from pathlib import Path

from PySide6.QtCore import QSettings, QStandardPaths
from PySide6.QtWidgets import QApplication

from tatica.banco import Banco
from tatica.janela import Janela

app = QApplication(sys.argv)
app.setApplicationName("TreinoTatica")
pasta = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
banco = Banco(Path(pasta) / "progresso.db")
config = QSettings("TreinoTatica", "TreinoTatica")
caminho = sys.argv[1] if len(sys.argv) > 1 else config.value("base")
if caminho and not Path(caminho).exists():
    caminho = None
janela = Janela(banco, caminho)
janela.show()
codigo = app.exec()
if janela.caminho:
    config.setValue("base", janela.caminho)
banco.fechar()
sys.exit(codigo)
