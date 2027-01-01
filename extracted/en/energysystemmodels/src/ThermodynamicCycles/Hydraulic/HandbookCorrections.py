"""Corrections pratiques issues du Handbook of Hydraulic Resistance (Idelchik).

Objectif:
- garder les correlations existantes;
- ajouter des ajustements optionnels pour tenir compte des recommandations
  de rugosite et de section non circulaire.

Rappels du handbook (sections generales):
- En turbulent (Re > ~1e3), zeta est souvent peu sensible a Re.
- Influence de la rugosite sur pertes locales: facteur typique ~1.1 a 1.2 pour
  Re > 4e4 (selon niveau de rugosite).
- Pour sections polygonales/rectangulaires avec ratio de cotes entre 0.6 et 1.7,
  les coefficients circulaires peuvent etre utilises en premiere approximation.
"""


def handbook_local_multiplier(
    reynolds,
    apply_corrections=False,
    roughness_multiplier=None,
    aspect_ratio=None,
):
    """Retourne un multiplicateur global a appliquer a un coefficient local zeta.

    Parametres
    ----------
    reynolds : float
        Nombre de Reynolds local.
    apply_corrections : bool
        Active les corrections handbook.
    roughness_multiplier : float|None
        Facteur impose par l'utilisateur (ex: 1.1 ou 1.2).
    aspect_ratio : float|None
        Ratio a/b pour section non circulaire. Si 0.6<=ratio<=1.7 -> facteur 1.0.
        En dehors de cette plage, un facteur conservatif leger est applique.
    """
    if not apply_corrections:
        return 1.0

    multiplier = 1.0

    # Rugosite : recommandation handbook ~ +10% a +20% sur zeta en Re eleve.
    if roughness_multiplier is not None:
        if roughness_multiplier <= 0:
            raise ValueError('roughness_multiplier doit etre > 0')
        multiplier *= float(roughness_multiplier)
    elif reynolds is not None and reynolds > 4.0e4:
        multiplier *= 1.1

    # Section non circulaire: toleree sans correction sur la plage 0.6..1.7.
    if aspect_ratio is not None:
        ratio = float(aspect_ratio)
        if ratio <= 0:
            raise ValueError('aspect_ratio doit etre > 0')
        if ratio < 0.6 or ratio > 1.7:
            multiplier *= 1.05

    return multiplier
