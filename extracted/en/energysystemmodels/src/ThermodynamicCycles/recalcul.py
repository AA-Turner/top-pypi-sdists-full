"""Recalcul d'un meme objet : un resultat n'est pas une saisie (VB61, 10/12/2026).

Plusieurs modeles ecrivent leur resultat dans un attribut qui sert aussi
d'entree (``Compressor.Q_comp`` : ``None`` = a calculer). Au calcul suivant,
cette valeur passait pour une consigne : ``HP_bar`` de 20 a 10 bar sur un meme
compresseur rendait 5,53 kW au lieu de 3,51, sans message.

Regle : un objet recalcule rend le meme resultat qu'un objet neuf portant les
memes saisies. ``publier`` ecrit le resultat et retient la saisie remplacee ;
``oublier`` la remet, en tete du calcul suivant, si l'appelant n'a rien ecrit
entre-temps.

La comparaison porte sur l'IDENTITE de la valeur (``is``), pas sur l'egalite :
un rayon calcule a 0,02 m puis saisi a 0.02 est une saisie. Limite : apres
``pickle``, l'identite est perdue et les resultats redeviennent des saisies.

Le premier calcul d'un objet n'est pas modifie.
"""


def publier(modele, nom, valeur, cible=None):
    """Ecrit ``valeur`` dans ``nom`` (de ``modele``, ou du port ``cible``)."""
    registre = modele.__dict__.setdefault('_resultats_publies', {})
    # `cible` reste None pour le modele lui-meme : une copie (copy.copy) ne doit
    # pas remettre les saisies de l'original
    porteur = modele if cible is None else cible
    cle = (None if cible is None else id(cible), nom)
    saisie = getattr(porteur, nom)
    if cle in registre and registre[cle][3] is saisie:
        saisie = registre[cle][2]            # deja publie pendant ce calcul
    registre[cle] = (cible, nom, saisie, valeur)
    setattr(porteur, nom, valeur)


def oublier(modele):
    """Remet les saisies remplacees par le calcul precedent."""
    for cible, nom, saisie, valeur in modele.__dict__.pop(
            '_resultats_publies', {}).values():
        porteur = modele if cible is None else cible
        if getattr(porteur, nom) is valeur:
            setattr(porteur, nom, saisie)


def refuser(modele, message, sorties=('Outlet',), sauf=()):
    """Refuse une saisie (VB49) : vide les resultats, puis leve ``ValueError(message)``.

    Resultats vides : ceux de ``INTERFACE['resultats']`` et ``df``. Sur les ports
    ``sorties`` : debit, enthalpie, et la pression si le modele l'a lui-meme
    ecrite (une pression aval IMPOSEE par l'appelant est une donnee, elle reste).
    ``sauf`` : resultats qui servent aussi de saisie.
    """
    for r in getattr(type(modele), 'INTERFACE', {}).get('resultats', ()):
        if r['k'] in modele.__dict__ and r['k'] not in sauf:
            setattr(modele, r['k'], None)
    if 'df' in modele.__dict__:
        modele.df = []
    for nom in sorties:
        port = getattr(modele, nom, None)
        if port is None:
            continue
        port._F = None                       # sans rappel : rien a propager
        port.h = None
        ecrite = getattr(modele, '_pp_outlet_value', None)
        if ecrite is not None and port._P == ecrite:
            port._P = None
            modele._pp_outlet_value = None
    raise ValueError(message)
