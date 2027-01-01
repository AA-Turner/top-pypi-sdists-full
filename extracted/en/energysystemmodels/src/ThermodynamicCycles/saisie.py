# -*- coding: utf-8 -*-
"""Lecture d'un nombre saisi dans un champ (10/12/2026, VB29).

Un seul endroit, partagé par les nœuds PyqtSimulator, les noyaux et le solveur
nodal. Avant, chacun faisait `float(texte)` et rendait son propre défaut en cas
d'échec : « 7,5 » valait 0 dans l'interface et 1 en simulation temporelle, sans
message (invariant n° 2 de CLAUDE.md).
"""


class SaisieIllisible(ValueError):
    """Texte non vide qui n'est pas un nombre. Le message nomme le champ."""


def lire_nombre(valeur, defaut=0.0, champ=""):
    """Nombre saisi dans un champ.

    * vide ou ``None`` : ``defaut`` (champ non renseigné) ;
    * « 7.5 » et « 7,5 » : 7,5 ;
    * autre texte, dont « 1,234.5 » et « 1,2,3 » (ambigus) : `SaisieIllisible`.
    """
    if valeur is None:
        return float(defaut)
    if not isinstance(valeur, str):
        try:
            return float(valeur)
        except (TypeError, ValueError):
            raise SaisieIllisible("Champ « %s » : %r n'est pas un nombre." % (champ, valeur)) from None
    texte = valeur.strip()
    if not texte:
        return float(defaut)
    if texte.count(",") == 1 and "." not in texte:
        texte = texte.replace(",", ".")
    try:
        return float(texte)
    except ValueError:
        raise SaisieIllisible("Champ « %s » : « %s » n'est pas un nombre." % (champ, valeur)) from None


def lire_liste(valeur, champ=""):
    """Liste « 44, 35.5, 20 » : virgule ou point-virgule entre les valeurs, donc
    décimales avec un point. Vide : liste vide. Un élément illisible refuse toute
    la liste (une courbe de pompe était remplacée par la courbe d'exemple, sans
    message, jusqu'au 10/12/2026 -- VB44)."""
    valeurs = []
    for element in str("" if valeur is None else valeur).replace(";", ",").split(","):
        if element.strip():
            try:
                valeurs.append(float(element))
            except ValueError:
                raise SaisieIllisible("Champ « %s » : « %s » n'est pas un nombre (liste « %s »)."
                                      % (champ, element.strip(), valeur)) from None
    return valeurs


def verifier_courbe(nom, **colonnes):
    """Refuse des colonnes de longueurs différentes, en donnant chaque nombre de
    valeurs : « 0,4, 0,8, 0,6 » en compte six."""
    if len({len(c) for c in colonnes.values()}) > 1:
        raise ValueError("%s : la courbe n'a pas le même nombre de valeurs partout (%s). "
                         "La virgule sépare les valeurs : écrire les décimales avec un point."
                         % (nom, ", ".join("%s : %d" % (k, len(c)) for k, c in colonnes.items())))
