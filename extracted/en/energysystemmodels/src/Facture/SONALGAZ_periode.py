# -*- coding: utf-8 -*-
"""Période des factures SONALGAZ (Algérie) : nombre de mois facturés et validité du barème de 2016.

Règle commune à ``SONALGAZ_Elec`` et ``SONALGAZ_gaz``. La redevance, la puissance et le débit sont des prix PAR MOIS :
décision CREG D/22-15/CD du 29/12/2015, art. 10 (gaz) ; brochure CREG 2016 « haute tension A et moyenne pression »,
p. 5, 8, 10 et 12 (« Montant mensuel de la facture »). Ces textes ne donnent aucune règle de prorata.
"""
#: Durée moyenne d'un mois et écart admis (dates de relève décalées), en jours.
JOURS_PAR_MOIS = 365.25 / 12
TOLERANCE_JOURS = 5


def nombre_de_mois(nb_jours):
    """Nombre entier de mois d'une période de ``nb_jours`` jours ; 1 en dessous d'un mois.

    Refus si la période s'écarte de plus de 5 jours d'un nombre entier de mois.
    """
    n = max(1, round(nb_jours / JOURS_PAR_MOIS))
    if nb_jours > JOURS_PAR_MOIS and abs(nb_jours - n * JOURS_PAR_MOIS) > TOLERANCE_JOURS:
        raise ValueError("Période de {} jours : ce n'est pas un nombre entier de mois, et le barème est mensuel. "
                         "Découper la période ou saisir nb_mois.".format(nb_jours))
    return n


def periode_facturee(nb_jours, nb_mois, trimestrielle):
    """(mois facturés, libellé, avertissements) ; ``nb_mois`` saisi l'emporte sur les dates.

    ``trimestrielle`` : basse tension ou basse pression, facturée au moins un trimestre.
    """
    habituel, libelle = (3, "trimestre") if trimestrielle else (1, "mois")
    avertissements = []
    if nb_jours < 1:
        raise ValueError("Période : la date de fin précède la date de début.")
    if nb_mois is not None:
        if isinstance(nb_mois, (bool, str)) or nb_mois != nb_mois or nb_mois < 1 or nb_mois % 1:
            raise ValueError("nb_mois : nombre entier de mois attendu, au moins 1 (reçu %r)." % (nb_mois,))
        n = int(nb_mois)
    elif nb_jours <= habituel * JOURS_PAR_MOIS + TOLERANCE_JOURS:
        n = habituel
        if nb_jours < habituel * JOURS_PAR_MOIS - TOLERANCE_JOURS:
            avertissements.append("Période de {} jours facturée comme un {} entier.".format(nb_jours, libelle))
    else:
        n = nombre_de_mois(nb_jours)
    return n, libelle if n == habituel else "{} mois".format(n), avertissements


def reserve_bareme(fin, confirme, factures):
    """Avertissement si la période finit après la dernière facture émise vérifiée ; None sinon."""
    if fin <= confirme:
        return None
    return ("Barème CREG D/22-15/CD du 01/01/2016 appliqué jusqu'au {:%d/%m/%Y}, sans confirmation après mars 2025 "
            "(dernière facture émise vérifiée, {}) : contrôler les prix sur une facture récente.".format(fin, factures))
