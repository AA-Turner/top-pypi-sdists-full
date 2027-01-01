from PyQt5.QtWidgets import *

import os
import sys
import ctypes

# Ajout du chemin vers le dossier parent pour importer les modules
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

# Import du module CalculatorWindow depuis PyqtSimulator
from PyqtSimulator.calc_window import CalculatorWindow

# Sous Windows, definir l'AppUserModelID avant QApplication pour que la barre
# des taches prenne bien l'icone de l'application (et non celle de python.exe).
if sys.platform.startswith("win"):
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "zoheirhadid.energysystemmodels.pyqtsimulator.rtd.v2"
        )
    except Exception:
        pass

# Initialisation de l'application PyQt
def main():
    """Start the GUI without re-entering it in spawned backend workers."""
    app = QApplication(sys.argv)

# Metadonnees application (utile pour certaines integrations desktop).
    app.setApplicationName("EnergySystemModels PyqtSimulator")
    app.setDesktopFileName("energysystemmodels-pyqtsimulator")

# Appliquer l'icone au niveau application avant creation de la fenetre.
    app.setWindowIcon(CalculatorWindow.build_app_icon())

# Définition du style de l'application
    app.setStyle('Fusion')

# Création de la fenêtre de la calculatrice
    wnd = CalculatorWindow()
    wnd.setWindowIcon(CalculatorWindow.build_app_icon())

# Affichage de la fenêtre
    wnd.show()

# Exécution de l'application
    return app.exec_()


def _interactive_import():
    """Vrai quand le module est importe depuis une CONSOLE Python interactive
    (REPL, console VS Code) dans le processus principal.

    `from PyqtSimulator import main` lancait l'IHM jusqu'au 27/07/2026 ; la
    garde `__main__` ajoutee avec les calculs en processus separes (spawn) a
    rendu cette commande muette : l'import reussissait, aucune fenetre ne
    s'ouvrait. Le lancement a l'import est retabli pour la console SEULE --
    jamais dans un processus de calcul (spawn), un script ou pytest."""
    import multiprocessing
    interactive = hasattr(sys, "ps1") or bool(getattr(sys.flags, "interactive", 0))
    return (interactive
            and multiprocessing.current_process().name == "MainProcess"
            and "pytest" not in sys.modules)


if __name__ == "__main__":
    sys.exit(main())
elif _interactive_import():
    # pas de sys.exit : la console reste utilisable apres fermeture de la fenetre
    main()
