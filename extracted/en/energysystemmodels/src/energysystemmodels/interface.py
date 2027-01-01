"""Interface déclarée des classes de calcul (paramètres, résultats, ports).

Chaque classe de calcul peut porter un attribut de classe ``INTERFACE`` : un dictionnaire LITTÉRAL (lisible sans
importer le module, par ``ast.literal_eval``) qui dit ce qu'un programme doit renseigner et ce qu'il peut lire.

    INTERFACE = {
        'titre': 'Pompe centrifuge',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],           # attributs FluidPort
        'parametres': [{'k': 'Pdischarge_bar', 'l': 'Pression de refoulement', 'u': 'bar', 'defaut': None}, ...],
        'choix': [{'k': ..., 'l': ..., 'options': [...], 'defaut': ...}],
        'resultats': [{'k': 'W_pump', 'l': "Puissance à l'arbre", 'u': 'W'}, ...],
    }

Les clés ``k`` sont des attributs réels de l'instance (vérifié par ``verifier``). Unités SI ou celles de
l'attribut. Purement descriptif : aucune incidence sur le calcul.
"""
import ast
import importlib
import inspect

from pathlib import Path

CLES = ('titre', 'entrees', 'sorties', 'parametres', 'choix', 'resultats', 'constructeur', 'exemple_entrees')
# 'exemple_entrees': [{fluide, debit_kg_s, t_c, p_bar}] un courant d'exemple par port d'entrée, quand l'eau à
# 20 °C proposée par défaut ne convient pas à la classe (frigorigène en vapeur, vapeur haute pression, air…).
# 'constructeur': {argument: valeur d'exemple} pour une classe dont __init__ exige des arguments ;
# ses paramètres et choix sont alors les noms des arguments du constructeur, ou des attributs de l'instance
# posés après construction (ex. ``To``, température de sortie d'eau d'une chaudière).


def interface(cls):
    """Interface déclarée d'une classe (dict) ou None."""
    # propre à la classe : une sous-classe n'hérite pas de la déclaration de sa base
    return cls.__dict__.get('INTERFACE')


def verifier(cls):
    """Liste des erreurs de l'interface d'une classe : clés inconnues, attributs absents de l'instance."""
    itf = interface(cls)
    if itf is None:
        return ['pas d\'INTERFACE']
    erreurs = [f"clé inconnue {k!r}" for k in itf if k not in CLES]
    exemple = itf.get('constructeur')
    obj = cls(**exemple) if exemple else cls()
    arguments = set(inspect.signature(cls.__init__).parameters) if exemple else None
    for groupe in ('parametres', 'choix'):
        for g in itf.get(groupe, []):
            if arguments is not None:
                # argument du constructeur, ou attribut posé après construction (ex. ``To`` d'une chaudière :
                # api_esm pose par setattr ce qui n'est pas un argument)
                if g['k'] not in arguments and not hasattr(obj, g['k']):
                    erreurs.append(f"{groupe}: argument {g['k']!r} absent du constructeur et de l'instance")
            elif not hasattr(obj, g['k']):
                erreurs.append(f"{groupe}: attribut {g['k']!r} absent de l'instance")
    # un résultat peut n'être créé que par calculate() : on le cherche écrit dans le module de la classe
    # ... ou dans le module d'une classe parente (calcul hérité)
    source = ''
    for base in cls.__mro__:
        try:
            source += Path(inspect.getsourcefile(base)).read_text(encoding='utf-8', errors='replace')
        except (TypeError, OSError):
            pass
    for g in itf.get('resultats', []):
        if not hasattr(obj, g['k']) and f"self.{g['k']}" not in source:
            erreurs.append(f"resultats: attribut {g['k']!r} jamais écrit par la classe")
    for port in itf.get('entrees', []) + itf.get('sorties', []):
        if not hasattr(obj, port):
            erreurs.append(f"port {port!r} absent de l'instance")
    return erreurs


def lire_interface_statique(fichier):
    """Interfaces déclarées dans un fichier source, sans l'importer : {nom de classe: dict}."""
    arbre = ast.parse(Path(fichier).read_text(encoding='utf-8-sig', errors='replace'))  # BOM toléré
    sortie = {}
    for n in arbre.body:
        if isinstance(n, ast.ClassDef):
            for st in n.body:
                if (isinstance(st, ast.Assign) and len(st.targets) == 1
                        and getattr(st.targets[0], 'id', None) == 'INTERFACE'):
                    sortie[n.name] = ast.literal_eval(st.value)
    return sortie


def classe(chemin):
    """Classe par son chemin complet, ex. 'ThermodynamicCycles.Pump.Pump.Object'."""
    module, nom = chemin.rsplit('.', 1)
    return getattr(importlib.import_module(module), nom)


__all__ = ["interface", "verifier", "lire_interface_statique", "classe", "CLES"]
