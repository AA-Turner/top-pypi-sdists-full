from setuptools import setup, find_packages, find_namespace_packages
from pathlib import Path


# Add the documentation URL to the long description
with open("README.md","r",encoding="utf-8") as fh:
    long_description=fh.read()

pyqt_json_examples = [
    str(path.relative_to("src/PyqtSimulator")).replace("\\", "/")
    for pattern in ("*.json", "*.csv")
    for path in Path("src/PyqtSimulator/json").rglob(pattern)
]


setup(
    name='energysystemmodels',


    version='202612282130',  # AAAAMMJJNNNN (12 chiffres ; > 20261212.post1135 envoye a la main)

    license='PolyForm-Noncommercial-1.0.0',  # LICENSE ; licence commerciale sur demande

    description='Energy systems models are the mathematical models that are developed in order to represent as reliably as possible various energy-related problems.',

    
    classifiers =[   'Programming Language :: Python :: 3',
    'Programming Language :: Python :: 3.6',
    'Programming Language :: Python :: 3.7',
    'Programming Language :: Python :: 3.8',
    'Programming Language :: Python :: 3.9',
    'Programming Language :: Python :: 3.10', "License :: Free for non-commercial use",
        "Operating System :: OS Independent",],
    package_dir = {"":"src"},
    packages=find_packages(where="src"),
    # module seul a la racine de src/, importe par Distillation et FluidPort.kij :
    # find_packages ne le voit pas (test/Core/test_paquet_complet.py)
    py_modules=['kij_peng_robinson'],
    package_data={
        "": ["*.ini", "*.json"],
        "Facture": ["spot_fr.csv.gz"],
        # stations meteo de France (Building.epw_france) : catalogue, fichiers
        # EPW et leur notice de provenance (SOURCE.txt)
        "Building": ["donnees_epw_france/*.csv", "donnees_epw_france/*.txt",
                     "donnees_epw_france/*.epw.gz",
                     "donnees_epw_france/*.epw.xz", "donnees_epw_france/*.epw",
                     # annee meteo d'essai FABRIQUEE (exemples sans reseau)
                     "donnees_meteo/*.epw.gz"],
        "IPMVP": ["IPMVP_input.xlsx"],
        "PyqtSimulator": [
            "config.ini",
            "qss/*.qss",
            *pyqt_json_examples,
            "icons/*.*",
            "nodes/icons/*.*",
            "nodes/icons/pid/*.*",
        ],
    },
   
    #py_modules=['AHU.HeatingCoil'],
    #packages=['ahu', 'ahu.Coil'],
    python_requires=">=3.7",
    

    long_description=long_description,
    long_description_content_type="text/markdown",
    # CoolProp, scipy, thermo et chemicals etaient IMPORTES sans etre declares :
    # `import ThermodynamicCycles` echouait en environnement propre, et
    # `Distillation/PengRobinson.py` (donc toute la colonne) etait du code mort --
    # `test/Distillation` ne collectait meme pas. Boucle 2026-09-14, it. 17.
    #
    # RETIRES en it. 51 : `sip` et `PyQt-builder` sont des outils de BUILD C++
    # (compilation de liaisons Qt). Verifie par analyse AST de tout `src/` :
    # AUCUN fichier ne les importe. Les installer alourdit la roue et peut
    # meme echouer la ou aucun compilateur n'est disponible. CLAUDE.md le
    # demandait deja ; c'est fait.
    #
    # `fluids` et `pyfluids` restent declares bien qu'AUCUN fichier ne les
    # importe : ce n'est pas un oubli. L'invariant n.6 du depot designe
    # `fluids` comme la source des correlations hydrauliques manquantes -- la
    # dependance est posee pour la delegation a venir. `pyfluids`, lui, n'a
    # aucune justification ecrite : a trancher (item 51 de la file).
    # DEPENDANCES : chaque nom ci-dessous doit etre importe quelque part dans
    # src/.
    #
    # `fluids` est importe (HeatTransfer.DoublePipe, Metering) :
    # l'invariant n.6 du depot le designe comme la source des correlations
    # hydrauliques manquantes. Il ne coute
    # rien -- il n'exige que numpy et scipy, deja requis.
    #
    # `pyfluids` a ete RETIRE (it. 64). Jamais importe, aucune justification
    # ecrite, et surtout : il exige `coolprop==8.0.0`, une version EXACTE. Le
    # declarer epinglait donc CoolProp -- utilise, lui, dans 27 fichiers --
    # pour tous les installateurs de la bibliotheque, au profit d'un paquet
    # que personne n'importe. Verrouille par test/Core/test_dependances_declarees.py.
    #
    # `CoolProp<8.1` (13/12/2026, decision de Zoheir) : CoolProp 8.1.0 refuse la
    # conductivite et la viscosite d'un etat DIPHASIQUE (ValueError « not defined
    # for two-phase states »), que FluidPort calcule a chaque port ; un simple
    # cycle frigorifique (Chiller, detendeur) plantait sur une installation neuve.
    # A lever quand FluidPort traitera ce cas (test_dependances_declarees.py).
    #
    # `tkintertable` retire le 12/12/2026 avec `TkinterGUI` (interface abandonnee,
    # remplacee par le noeud « Groupe froid (cycle) » de PyqtSimulator) : il ne
    # s'installait plus sous Python >= 3.12 et un seul fichier l'importait.
    #
    # `sip` et `PyQt-builder` avaient ete retires a l'it. 51 pour le meme
    # motif (outils de build C++, jamais importes a l'execution).
    install_requires=["pandas>=2,<4","CoolProp<8.1","scipy>=1.9","thermo","chemicals","fluids","ht","pylab-sdk~=1.3.2","matplotlib","numpy","pyqtgraph","PyQt5!=5.15.12","scikit-learn","beautifulsoup4","tqdm","statsmodels","python-docx","pvlib","gekko","pymoo>=0.6","networkx","openpyxl","requests",
                      # PyqtSimulator.schema_import : scene proposee depuis un schema SVG, PDF ou image, sans
                      # logiciel exterieur (demande du 23/12/2026) ; importes seulement a l'usage.
                      # Installes d'office sur les postes (Windows, macOS), pas sous Linux : un serveur de
                      # calcul n'ouvre jamais l'interface. Poste Linux : energysystemmodels[schema].
                      "opencv-python; platform_system != 'Linux'","pypdfium2; platform_system != 'Linux'",
                      "rapidocr-onnxruntime; platform_system != 'Linux'","pillow",],
    # Reseaux d'echangeurs (PinchAnalysis.HEN) AUTOPORTANTS depuis le 12/12/2026 : les trois
    # solveurs open source sont requis par le coeur -- gekko (IPOPT local, remote=False),
    # scipy >= 1.9 (linprog/milp HiGHS du transbordement), pymoo >= 0.6 (GA de Yang et al. 2025).
    # "hen", "gekko" et "ga" restent declares pour ne pas casser les commandes d'installation
    # existantes ; ils n'ajoutent plus rien.
    extras_require={"dev":["pytest>=3.7",],"combustion":["cantera"],"hen":["pymoo>=0.6"],
                    "gekko":["gekko"],"ga":["pymoo>=0.6"],
                    "schema":["opencv-python","pypdfium2","rapidocr-onnxruntime"]},
    #url="https://github.com/ZoheirHADID/EnergySystemModels",
    author="Zoheir HADID",
    author_email="zoheir.hadid@gmail.com",
    project_urls={
        'Homepage': 'https://www.energysystemmodels.eu',
        'Documentation': 'https://www.energysystemmodels.eu/aide/',
    },
    )
