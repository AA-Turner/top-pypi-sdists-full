"""Journal des calculs : avertissements et erreurs de la librairie dans un fichier.

    from energysystemmodels import activer_journal
    activer_journal("calcul.log")

Le module ``logging`` de Python n'enregistre que ce qu'on lui envoie. Les
classes de la librairie signalent leurs erreurs par des exceptions et leurs
alertes par ``warnings.warn`` : ``activer_journal`` y ajoute les deux.

Sont ecrits : les appels a ``logging`` (dont les erreurs que le calcul contourne
par une methode de secours), les avertissements, et les exceptions qui arretent
le programme. Une exception que VOTRE code attrape n'arrive pas jusqu'ici :
l'ecrire avec ``logging.exception("...")`` dans le ``except``.
"""

import logging
import sys
import threading
import warnings

_FORMAT = "%(asctime)s %(levelname)s %(name)s : %(message)s"
#: librairies tierces bavardes : seulement a partir de WARNING
_TIERCES = {"matplotlib", "PIL", "fontTools", "urllib3", "numba", "asyncio"}
_etat = None


def _utile(record):
    return record.levelno >= logging.WARNING or record.name.split(".")[0] not in _TIERCES


def activer_journal(fichier="calcul.log", niveau="INFO"):
    """Ecrit dans ``fichier`` (complete, jamais efface) les messages de niveau ``niveau`` et plus.

    ``niveau="DEBUG"`` ajoute les essais internes sans consequence. L'affichage
    habituel a l'ecran ne change pas. Un second appel remplace le premier.
    Rend le ``logging.FileHandler`` utilise.
    """
    global _etat
    seuil = logging.getLevelName(niveau.upper()) if isinstance(niveau, str) else niveau
    if not isinstance(seuil, int):
        raise ValueError(f"activer_journal : niveau = {niveau!r} inconnu ; "
                         "admis : DEBUG, INFO, WARNING, ERROR, CRITICAL")
    handler = logging.FileHandler(str(fichier), encoding="utf-8")
    desactiver_journal()
    handler.setLevel(seuil)
    handler.setFormatter(logging.Formatter(_FORMAT))
    handler.addFilter(_utile)
    racine = logging.getLogger()
    avant = (racine.level, warnings.showwarning, sys.excepthook, threading.excepthook)
    racine.addHandler(handler)
    racine.setLevel(min(racine.level or logging.WARNING, seuil))

    def direct(niveau_, nom, message, exc_info=None):
        # vers le fichier seul : l'ecran a deja son affichage habituel
        if niveau_ >= handler.level:
            handler.handle(logging.LogRecord(nom, niveau_, "", 0, message, None, exc_info))

    def montrer(message, category, filename, lineno, file=None, line=None):
        if file is None:
            direct(logging.WARNING, "avertissement",
                   f"{category.__name__} : {message} ({filename}, ligne {lineno})")
        avant[1](message, category, filename, lineno, file, line)

    def sortie(type_, valeur, trace):
        if issubclass(type_, Exception):
            direct(logging.ERROR, "erreur", f"{type_.__name__} : {valeur}", (type_, valeur, trace))
        avant[2](type_, valeur, trace)

    def sortie_fil(args):
        if issubclass(args.exc_type, Exception):
            direct(logging.ERROR, "erreur", f"{args.exc_type.__name__} : {args.exc_value}",
                   (args.exc_type, args.exc_value, args.exc_traceback))
        avant[3](args)

    warnings.showwarning, sys.excepthook, threading.excepthook = montrer, sortie, sortie_fil
    _etat = (handler, avant, (montrer, sortie, sortie_fil))
    return handler


def desactiver_journal():
    """Ferme le fichier et retablit l'etat d'avant ``activer_journal``. Sans effet s'il est inactif."""
    global _etat
    if _etat is None:
        return
    handler, avant, poses = _etat
    _etat = None
    racine = logging.getLogger()
    racine.removeHandler(handler)
    handler.close()
    racine.setLevel(avant[0])
    # ne retire que ce qui est encore en place : un autre outil a pu passer apres
    if warnings.showwarning is poses[0]:
        warnings.showwarning = avant[1]
    if sys.excepthook is poses[1]:
        sys.excepthook = avant[2]
    if threading.excepthook is poses[2]:
        threading.excepthook = avant[3]
