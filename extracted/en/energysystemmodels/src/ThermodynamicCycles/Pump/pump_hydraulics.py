"""pump_hydraulics -- NPSH, similitude et domaine de validite des courbes.

Fonctions PURES (sans etat) qui completent `Pump.Object` sans rien y changer :
le module de pompe interpole une courbe constructeur, il ne modelisait ni la
cavitation ni la transposition de vitesse (story 80-16).

TROIS CONTRAINTES QUE LES SOURCES IMPOSENT
------------------------------------------

1. LE NPSH REQUIS NE SE CALCULE PAS. Lapray l'ecrit sans ambiguite :

     << Les courbes de cavitation d'une pompe ne peuvent etre obtenues,
        aujourd'hui encore, qu'exclusivement par la voie experimentale >>
     -- TI B 4 313, 1994, p. B 4 313-4.

   Le NPSH DISPONIBLE se calcule depuis l'installation ; le NPSH REQUIS est
   une DONNEE CONSTRUCTEUR que ce module CONSOMME et ne produit jamais.
   Aucune fonction d'ici ne rend un NPSH requis, et c'est deliberé.

2. LE NPSH DES CATALOGUES EST CONVENTIONNEL, ET SON NOM EST IMPROPRE. Ce que
   les constructeurs publient est le (NPSH)_C : la valeur pour laquelle la
   hauteur totale d'elevation chute de 3 % -- un seuil ARBITRAIRE, un critere
   parmi huit recenses par l'article, qui qualifie la designation
   << (NPSH)req >> d'IMPROPRE (B 4 313, p.3).

     -> A NPSH_disponible = NPSH_C, LA POMPE CAVITE DEJA : la chute de 3 %
        est constatee. Une marge nulle n'est PAS un fonctionnement sain.

3. LA CAVITATION INVALIDE LES LOIS DE SIMILITUDE.

     << Les raisonnements conduisant aux proprietes de similitude supposent
        implicitement l'homogeneite de l'ecoulement liquide. Lorsqu'il y a
        cavitation [...] les proprietes de similitude qui viennent d'etre
        enoncees ne sont plus valables. >>
     -- TI B 4 402, 1991, p. B 4 402-11, section 7.3.

   Les deux moities de la story sont donc COUPLEES : transposer une courbe a
   vitesse reduite rapproche du seuil de cavitation, c'est-a-dire du domaine
   ou la transposition cesse d'etre valable. `transpose_speed()` REFUSE de
   transposer un point declare cavitant.

THEOREME DE RATEAU -- ET SON STATUT
-----------------------------------
A OUVERTURE CONSTANTE, pour UNE MEME turbomachine :

    q_V ~ omega        E ~ omega^2        P_i ~ omega^3
    ouverture O et rendement interne eta_i INVARIANTS

TI B 4 402, 1991, p.7. Deux precisions de la source, qui changent l'usage :

- C'est une RECIPROQUE : on part de l'ouverture constante pour en DEDUIRE la
  similitude, et non l'inverse. C'est ce sens-la qui est utilisable.
- Le theoreme est EMPIRIQUE : << Celui-ci ne peut etre demontre sans le
  secours de l'experience >>. Il ne s'agit pas d'un resultat purement
  theorique -- meme fondement experimental que les courbes de cavitation.

CHANGEMENT DE FLUIDE. La nature du fluide n'apparait que par rho, dans le
seul coefficient de puissance : en similitude, un changement de fluide ne
modifie NI q_V, NI E, NI eta_i, et agit sur la seule puissance interne,
proportionnellement a rho (B 4 402, p.7).

ROGNAGE DE ROUE -- HORS PERIMETRE, ET POURQUOI
----------------------------------------------
Le rognage n'est PAS une variation de vitesse. Karassik previent que les
hypotheses des lois d'affinite appliquees au rognage sont << rarely if ever
fulfilled in practice >> (Pump Handbook, 4e ed., 2008, p.158), et le
theoreme de Rateau tel qu'enonce par B 4 402 porte explicitement sur une
MEME machine a vitesse variable : il ne dit rien du rognage. Aucune fonction
de rognage n'est fournie ici -- en offrir une avec les exposants de Rateau
serait presenter une approximation comme une identite. Le dimensionnement par rognage,
avec les corrections publiees (Stepanoff, Rutschi), est dans `Pump.PumpSelectionDesign`.

VALIDATION
----------
* `electrical_power` (puissance à l'arbre / (rendement du moteur x rendement du variateur)) :
  M. Bernier, *Design et efficacité énergétique en mécanique du bâtiment*, École Polytechnique de
  Montréal, 2000 (``bernier_2000``), relation 3.25 p. 100. Exemple 3.8 p. 99 (1 HP à l'arbre, moteurs de
  1 à 3 HP) : 1,325 / 1,304 / 1,305 / 1,371 HP pour 1,32 / 1,30 / 1,30 / 1,37 publiés. Exemple 3.13
  p. 108-109 : 1,885 puis 1,963 kW pour 1,88 et 1,96 ; 0,544 puis 0,640 kW pour 0,54 et 0,63 (le livre
  divise 0,54 arrondi). Exemple 3.14 p. 111 : 0,662 puis 0,752 kW pour 0,66 et 0,75.
  Test : test/Reference/test_vb177_moteur_variateur_bernier.py (25/12/2026, VB177).
* `transpose_speed`, `speed_ratio_factors` : Crane TP-410, Example 7-33
  (test/ThermodynamicCycles/test_pump_npsh_similitude.py) ; Jayamaha 2007 Example 4.1 et Bernier 2000
  Exemples 3.11, 3.13 et 3.14 par `Pump.Object.transpose_speed` (test/Reference/test_vb176_pompe_*.py,
  test_vb177_pompe_circuit_ouvert_bernier.py).
* NON VALIDÉ sur un cas publié dans ce module : `npsh_available`, `combine_parallel`,
  `transpose_power_for_density` (leurs tests vérifient la relation, pas un exemple chiffré d'ouvrage).
"""

import math


# --------------------------------------------------------------------------
# Conventions et constantes documentaires
# --------------------------------------------------------------------------

G = 9.80665
"""Acceleration normale de la pesanteur, m/s2 (valeur normalisee)."""

NPSH_C_CONVENTION = (
    "Le NPSH publie par un catalogue est le (NPSH)_C : la valeur pour "
    "laquelle la hauteur totale d'elevation chute de 3 %. C'est un critere "
    "CONVENTIONNEL parmi les huit recenses par TI B 4 313 (1994, p.3), qui "
    "qualifie la designation << (NPSH)req >> d'IMPROPRE. A marge nulle la "
    "pompe CAVITE DEJA : la chute de 3 % est constatee, pas evitee."
)

RATEAU_EXPONENTS = {'flow': 1, 'head': 2, 'power': 3}
"""Exposants du theoreme de Rateau -- TI B 4 402, 1991, p.7."""


class CavitationError(ValueError):
    """Operation refusee parce que le point est en regime cavitant.

    Sous-classe de ValueError pour rester rattrapable par un appelant
    existant, mais nomme la cause. Levee par `transpose_speed()` : la
    similitude n'est plus valable des qu'il y a cavitation (B 4 402, p.11).
    """


# --------------------------------------------------------------------------
# NPSH disponible -- la seule moitie qui se calcule
# --------------------------------------------------------------------------

def npsh_available(p_inlet, p_vapor, rho, z_suction=0.0, dh_suction=0.0,
                   g=G):
    """NPSH disponible d'une installation, en metres de colonne de liquide.

        NPSH_disp = (p_amont - p_vapeur) / (rho.g) + z - dH_aspiration

    `p_inlet`   : pression ABSOLUE amont, Pa.
    `p_vapor`   : pression de vapeur saturante a la temperature d'aspiration,
                  Pa. A obtenir de CoolProp, JAMAIS d'une correlation maison.
    `rho`       : masse volumique du liquide, kg/m3.
    `z_suction` : hauteur d'aspiration, m, POSITIVE EN CHARGE (le liquide
                  est au-dessus de la pompe) et negative en depression.
    `dh_suction`: perte de charge de la ligne d'aspiration, m.

    Aucune convention n'est devinee : les deux termes optionnels valent 0,
    ce qui rend la forme minimale (p_amont - p_v)/(rho.g).
    """
    if rho <= 0:
        raise ValueError("rho doit etre positive, recu %r" % (rho,))
    return (p_inlet - p_vapor) / (rho * g) + z_suction - dh_suction


def npsh_margin(npsh_avail, npsh_required):
    """Marge de NPSH, en metres.

    `npsh_required` est une DONNEE CONSTRUCTEUR, obtenue experimentalement
    (B 4 313, p.4). Elle entre ici, elle n'en sort jamais : ce module ne
    fournit deliberement AUCUNE fonction qui la produirait.

    ⚠️ Une marge NULLE n'est pas une limite saine -- voir NPSH_C_CONVENTION.
    """
    if npsh_required is None:
        raise ValueError(
            "npsh_required est une donnee constructeur : elle doit etre "
            "fournie. Ce module ne la calcule pas (TI B 4 313, p.4 : les "
            "courbes de cavitation sont exclusivement experimentales).")
    return npsh_avail - npsh_required


def cavitation_status(npsh_avail, npsh_required):
    """Qualifie un point d'aspiration face au NPSH de catalogue.

    Rend un triplet (etat, marge, avertissement) ou `etat` vaut :

      'cavitation'  marge <= 0 -- a marge NULLE la chute de 3 % est DEJA
                    constatee : ce n'est pas la limite du fonctionnement
                    sain, c'est le point ou le catalogue a mesure la chute ;
      'marge_faible' 0 < marge < 0.5 m ;
      'ok'          au-dela.

    Le seuil de 0,5 m n'a AUCUNE source : il n'est qu'un signal de vigilance
    et l'avertissement le dit. Aucune norme detenue ne fixe de marge
    minimale -- ISO 9906 n'est pas detenue (registre, available=False).
    """
    marge = npsh_margin(npsh_avail, npsh_required)
    if marge <= 0.0:
        etat = 'cavitation'
    elif marge < 0.5:
        etat = 'marge_faible'
    else:
        etat = 'ok'
    avertissement = NPSH_C_CONVENTION
    if etat == 'marge_faible':
        avertissement += (
            " Le seuil de 0,5 m employe ici pour signaler une marge faible "
            "n'a AUCUNE source : c'est un repere de vigilance, pas un "
            "critere normatif.")
    return (etat, marge, avertissement)


# --------------------------------------------------------------------------
# Courbe constructeur lue au debit de fonctionnement (10/11/2026)
# --------------------------------------------------------------------------

class OutOfCurveError(ValueError):
    """Debit hors de l'intervalle des points d'une courbe constructeur.

    Sous-classe de ValueError. Levee plutot que d'extrapoler : un catalogue
    ne publie rien hors de son trace, et le dit parfois en toutes lettres --
    KSB, livret de courbes Etanorm 1311.45/12-FR, p.4 : << Des informations
    sur les valeurs NPSH dans la plage de charge partielle ne sont pas
    fournies >> (en dessous de 0,3 x Qopt).
    """


def interpolate_constructor_curve(q, q_points, values):
    """Lit une courbe CONSTRUCTEUR au debit `q`, entre ses points.

    Sert a suivre, avec le point de fonctionnement, une grandeur que le
    catalogue donne en fonction du debit -- d'abord le (NPSH)_C, qui varie
    du simple au triple sur la plage d'une pompe normalisee.

    ⚠️ CE N'EST PAS UN CALCUL DE NPSH : la fonction ne produit rien que le
    constructeur n'ait mesure, elle relit ses points. La regle de TI B 4 313
    (p.4 : courbes de cavitation exclusivement experimentales) reste entiere.

    INTERPOLATION LINEAIRE PAR MORCEAUX, et pas le polynome de degre n-1 que
    `Pump.Object` ajuste sur la HMT : un polynome passant par huit points
    oscille entre eux, alors que la corde reste entre les deux valeurs qui
    l'encadrent. Le prix est une erreur de corde, a reduire en resserrant les
    points la ou la courbe se courbe.

    AUCUNE EXTRAPOLATION : hors de [min(q_points) ; max(q_points)] la
    fonction leve `OutOfCurveError`. Rendre la valeur du dernier point
    donnerait une marge plausible et fausse, du cote des forts debits
    justement, la ou le NPSH monte le plus vite.

    `q_points` doit etre strictement croissant, de meme longueur que
    `values`, et compter au moins deux points.
    """
    try:
        xs = [float(x) for x in q_points]
        ys = [float(y) for y in values]
    except TypeError:
        raise ValueError(
            "courbe constructeur : debits et valeurs doivent etre deux "
            "listes de nombres")
    if len(xs) != len(ys):
        raise ValueError(
            "courbe constructeur : %d debits pour %d valeurs"
            % (len(xs), len(ys)))
    if len(xs) < 2:
        raise ValueError(
            "courbe constructeur : au moins deux points sont necessaires, "
            "%d fourni(s). Pour une valeur unique, renseigner le NPSH requis "
            "scalaire." % len(xs))
    for a, b in zip(xs, xs[1:]):
        if not b > a:
            raise ValueError(
                "courbe constructeur : les debits doivent etre strictement "
                "croissants, recu %r" % (xs,))
    q = float(q)
    # Un debit converti (kg/s -> m3/h) retombe sur une borne a l'arrondi
    # pres : 1e-9 en relatif n'est pas une extrapolation, c'est la borne.
    arrondi = 1e-9 * max(abs(xs[0]), abs(xs[-1]))
    if xs[0] - arrondi <= q < xs[0]:
        q = xs[0]
    elif xs[-1] < q <= xs[-1] + arrondi:
        q = xs[-1]
    if not (xs[0] <= q <= xs[-1]):
        raise OutOfCurveError(
            "debit %.4g hors de la courbe constructeur [%.4g ; %.4g] : "
            "aucune valeur n'est publiee a ce debit et aucune n'est "
            "extrapolee" % (q, xs[0], xs[-1]))
    for i in range(len(xs) - 1):
        if q <= xs[i + 1]:
            t = (q - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + t * (ys[i + 1] - ys[i])
    return ys[-1]


# --------------------------------------------------------------------------
# Similitude -- theoreme de Rateau, et sa borne
# --------------------------------------------------------------------------

def speed_ratio_factors(omega_ref, omega_new):
    """Facteurs (debit, energie massique, puissance) pour omega_new/omega_ref.

    (r, r^2, r^3) avec r = omega_new / omega_ref -- TI B 4 402, p.7.
    """
    if omega_ref is None or omega_ref <= 0:
        raise ValueError("omega_ref doit etre strictement positive, recu %r"
                         % (omega_ref,))
    if omega_new is None or omega_new <= 0:
        raise ValueError("omega_new doit etre strictement positive, recu %r"
                         % (omega_new,))
    r = float(omega_new) / float(omega_ref)
    return (r, r ** 2, r ** 3)


def transpose_speed(omega_ref, omega_new, flows=None, heads=None,
                    powers=None, cavitating=False):
    """Transpose une courbe de pompe a une autre vitesse de rotation.

    Applique le theoreme de Rateau (B 4 402, p.7) : q_V ~ omega,
    E ~ omega^2, P_i ~ omega^3, a OUVERTURE CONSTANTE et sur une MEME
    machine. Le rendement interne est invariant : il n'est donc pas
    transpose, et aucune liste de rendements n'est acceptee -- l'omettre
    est l'enonce, pas un oubli.

    ⚠️ `cavitating=True` LEVE `CavitationError`. La similitude suppose
    l'homogeneite de l'ecoulement liquide ; des qu'il y a cavitation, ses
    proprietes << ne sont plus valables >> (B 4 402, p.11, section 7.3).
    Transposer quand meme rendrait des valeurs plausibles et fausses dans
    le domaine ou l'utilisateur en a le plus besoin -- reduire la vitesse
    rapproche justement du seuil de cavitation.

    ⚠️ CE N'EST PAS UNE FONCTION DE ROGNAGE. Voir la docstring du module.
    """
    if cavitating:
        raise CavitationError(
            "transposition refusee : le point de fonctionnement est declare "
            "cavitant. La cavitation invalide les lois de similitude "
            "(TI B 4 402, 1991, p.11). Retablir un NPSH disponible "
            "suffisant avant de transposer.")
    kq, kh, kp = speed_ratio_factors(omega_ref, omega_new)
    out = {}
    if flows is not None:
        out['flows'] = [q * kq for q in flows]
    if heads is not None:
        out['heads'] = [h * kh for h in heads]
    if powers is not None:
        out['powers'] = [p * kp for p in powers]
    return out


def transpose_power_for_density(power, rho_ref, rho_new):
    """Puissance interne apres changement de fluide, a similitude donnee.

    En similitude, un changement de la nature du fluide ne modifie NI le
    debit-volume, NI l'energie massique, NI le rendement interne : il agit
    sur la SEULE puissance interne, proportionnellement a rho
    (TI B 4 402, p.7). C'est la regle exacte du passage eau -> glycol.
    """
    if rho_ref <= 0:
        raise ValueError("rho_ref doit etre positive, recu %r" % (rho_ref,))
    return power * (float(rho_new) / float(rho_ref))


# --------------------------------------------------------------------------
# Pompes en PARALLELE -- la construction graphique, telle qu'elle est publiee
# --------------------------------------------------------------------------

PARALLEL_CONSTRUCTION = (
    "La courbe combinee de pompes en parallele se construit A HAUTEUR "
    "CONSTANTE : << At arbitrarily selected values of head, the flow on curve "
    "A at that head is doubled, which produces a point on curve B >> "
    "(M. Volk, Pump Characteristics and Applications, 2e ed., Taylor & "
    "Francis, 2005, section X << Parallel operation >>, p.141). Pour des "
    "pompes DIFFERENTES, c'est la meme regle : << adding the flow of the two "
    "pumps at arbitrarily selected values of head >> (p.143)."
)

PARALLEL_NOT_DOUBLE = (
    "Le debit de deux pompes en parallele n'est PAS le double de celui d'une "
    "seule : << the resultant flow when two pumps are operated in parallel in "
    "a system is not double the flow that one pump alone produces when "
    "operating by itself, a sometimes mistaken impression >>. Il ne le "
    "serait que si la courbe de reseau etait PLATE : << If the system curve "
    "is completely flat (i.e., if there is no friction losses in the system), "
    "then the flow would double >> (Volk 2005, p.142)."
)


def combine_parallel(heads, flow_at_head):
    """Courbe combinee de plusieurs pompes en parallele, a hauteur constante.

    `heads`        : hauteurs auxquelles la construction est faite (m) -- ce
                     sont les << arbitrarily selected values of head >> de la
                     source, l'appelant les choisit.
    `flow_at_head` : une fonction H -> Q par pompe. Convention imposee par la
                     construction : une pompe rend Q = 0 au-dessus de sa
                     hauteur a debit nul, faute de quoi la courbe combinee ne
                     pourrait pas << suivre la courbe A pendant un moment >>
                     quand la pompe B a une hauteur maximale plus basse
                     (Volk 2005, p.144).

    Rend la liste des debits combines, dans l'ordre de `heads`.

    CE N'EST PAS UNE MISE EN SERIE. En serie ce sont les HAUTEURS qui
    s'ajoutent a debit constant ; aucune fonction n'est fournie ici pour
    cela, et l'omission est deliberee tant qu'aucun cas publie n'est recoupe.
    """
    if not flow_at_head:
        raise ValueError("aucune pompe : la courbe combinee n'existe pas")
    combines = []
    for H in heads:
        total = 0.0
        for debit in flow_at_head:
            q = debit(H)
            if q is None or q < 0:
                q = 0.0
            total += q
        combines.append(total)
    return combines


# --------------------------------------------------------------------------
# Domaine de validite de la courbe interpolee
# --------------------------------------------------------------------------

def is_extrapolated(q, q_points):
    """Vrai si `q` sort de l'intervalle des points de la courbe fournie.

    Le module de pompe ajuste un polynome de degre n-1 sur n points : le
    polynome passe donc EXACTEMENT par tous les points -- c'est une
    interpolation de Lagrange, pas une regression. Hors de l'intervalle il
    extrapole en degre n-1, sans borne et sans avertissement.

    SIGNALER PLUTOT QUE BORNER : borner rendrait une hauteur plafonnee,
    donc un point de fonctionnement faux mais plausible. Meme regle que
    `velocity_status()` livre par la story 80-6.
    """
    if q is None or not q_points:
        return False
    return not (min(q_points) <= q <= max(q_points))


def extrapolation_spread(model_value, nearest_curve_value):
    """Ecart relatif entre une valeur extrapolee et le point de courbe le
    plus proche. Sans unite, destine au signalement uniquement."""
    if nearest_curve_value == 0:
        return float('inf')
    return abs(model_value - nearest_curve_value) / abs(nearest_curve_value)


# --------------------------------------------------------------------------
# Conversions US -> SI, testees a part (methode de la story 80-12)
# --------------------------------------------------------------------------

FT_TO_M = 0.3048
"""Pied international, exact par definition."""

GPM_TO_M3H = 0.2271247
"""Gallon US par minute -> m3/h. 231 in3 = 3.785411784 L, x60/1000."""

PSI_TO_PA = 6894.757293168361
"""Livre-force par pouce carre -> pascal (exact a la definition pres)."""


def ft_to_m(ft):
    """Pieds -> metres."""
    return ft * FT_TO_M


def gpm_to_m3h(gpm):
    """Gallons US par minute -> m3/h."""
    return gpm * GPM_TO_M3H


def psi_to_pa(psi):
    """psi -> Pa."""
    return psi * PSI_TO_PA


def water_head_from_pressure(p, rho, g=G):
    """Hauteur de colonne de liquide equivalente a une pression, m."""
    if rho <= 0:
        raise ValueError("rho doit etre positive, recu %r" % (rho,))
    return p / (rho * g)


def hydraulic_power(q_m3s, head_m, rho, g=G):
    """Puissance hydraulique utile, W : P = rho.g.q.H."""
    return rho * g * q_m3s * head_m


def shaft_power(q_m3s, head_m, rho, efficiency, g=G):
    """Puissance a l'arbre, W : P_hydraulique / rendement."""
    if not 0 < efficiency <= 1:
        raise ValueError(
            "le rendement doit etre dans ]0 ; 1], recu %r" % (efficiency,))
    return hydraulic_power(q_m3s, head_m, rho, g=g) / efficiency


# --------------------------------------------------------------------------
# Formes imperiales de Crane TP-410 ed. 2009, ch.7 << Pump Examples >>
# (pages IMPRIMEES 7-22 et 7-23 ; PDF 91 et 92 de l'exemplaire du depot).
# Elles ne remplacent pas les formes SI ci-dessus : elles servent a rejouer
# les exemples resolus tels qu'ils sont publies, sans conversion prealable.
# --------------------------------------------------------------------------

CRANE_BHP_CONSTANT = 247000.0
"""Constante de l'equation 5-8 de Crane : bhp = Q.H.rho / (247000 . eta_p),
avec Q en gpm, H en pieds et rho en lb/ft3."""

HP_TO_KW = 0.7457
"""Cheval-vapeur imperial -> kilowatt, valeur employee par Crane eq. 5-10."""

WATER_60F_LB_FT3 = 62.364
"""Masse volumique de l'eau a 60 F, Crane annexe A-7 (lb/ft3)."""


def npsha_crane_us(p_tank_psia, p_vapor_psia, rho_lb_ft3, z_tank_ft,
                   z_suction_ft, head_loss_ft):
    """NPSH disponible en pieds, forme imperiale de Crane (equation 5-1).

        NPSHa = 144/rho . (P't - P'vp) + (Zt - Zs) - hL

    `z_tank_ft` est le niveau du LIQUIDE et `z_suction_ft` celui de
    l'aspiration de la pompe : leur difference est NEGATIVE quand la pompe
    est au-dessus du reservoir, ce qui est le cas de l'exemple 7-32.
    Le facteur 144 convertit des psi en lb/ft2.

    ⚠️ `p_tank_psia` est ABSOLUE : l'exemple part de 5 psig et ajoute
    explicitement 14,7 psi avant d'entrer dans l'equation.
    """
    if rho_lb_ft3 <= 0:
        raise ValueError("rho doit etre positive, recu %r" % (rho_lb_ft3,))
    return (144.0 / rho_lb_ft3 * (p_tank_psia - p_vapor_psia)
            + (z_tank_ft - z_suction_ft) - head_loss_ft)


def brake_horsepower_us(q_gpm, head_ft, rho_lb_ft3, eta_pump):
    """Puissance a l'arbre en hp -- Crane TP-410, equation 5-8, p.5-4."""
    if not 0 < eta_pump <= 1:
        raise ValueError(
            "le rendement doit etre dans ]0 ; 1], recu %r" % (eta_pump,))
    return q_gpm * head_ft * rho_lb_ft3 / (CRANE_BHP_CONSTANT * eta_pump)


def electrical_horsepower(bhp, eta_motor, eta_vfd=1.0):
    """Puissance electrique absorbee en hp -- Crane equation 5-9.

    Le variateur est optionnel : `eta_vfd = 1` rend l'entrainement direct.
    """
    for eta in (eta_motor, eta_vfd):
        if not 0 < eta <= 1:
            raise ValueError(
                "les rendements doivent etre dans ]0 ; 1], recu %r" % (eta,))
    return bhp / (eta_motor * eta_vfd)


def electrical_power(shaft_power_W, eta_motor, eta_vfd=1.0):
    """Puissance electrique absorbee (W) -- Crane equation 5-9, en SI :
    puissance a l'arbre / (rendement moteur x rendement variateur). Meme
    relation et memes refus que `electrical_horsepower` (le rapport est sans
    dimension)."""
    return electrical_horsepower(shaft_power_W, eta_motor, eta_vfd)


def operating_cost(ehp, hours, cost_per_kwh):
    """Cout d'exploitation -- Crane equation 5-10.

        OC = 0,7457 . ehp . heures . prix_du_kWh

    Le 0,7457 est la conversion hp -> kW : la puissance ELECTRIQUE, pas
    celle a l'arbre, est celle qui est facturee.
    """
    return HP_TO_KW * ehp * hours * cost_per_kwh


def npsha_closed_form(a, b, mass_flow):
    """Forme fermee NPSHA = A - B.w^2 d'une ligne d'aspiration donnee.

    Rennels, *Pipe Flow*, 2e ed., Wiley, 2022, ch.20 p.251, resout ainsi
    l'aspiration d'une pompe de core spray : `A` rassemble la pression et la
    hauteur statique, `B` les pertes rapportees au carre du debit-masse.

    ⚠️ CONSTAT DE LA SOURCE, contre-intuitif et decisif pour l'usage : sur ce
    cas, passer d'un acier neuf a un acier corrode (rugosite x8,3) laisse la
    marge de NPSH << about the same >>, parce que la resistance accrue REDUIT
    le debit, ce qui reduit les pertes. L'effet ne se voit QUE si le point de
    fonctionnement est RECALCULE contre la courbe de reseau. Un calcul a
    debit IMPOSE conclurait a tort que la corrosion degrade la marge.
    """
    return a - b * mass_flow ** 2


def specific_speed_warning():
    """Pourquoi ce module n'expose pas << la >> vitesse specifique.

    B 4 402 (p.11, section 8.1) releve que l'usage a consacre PLUSIEURS
    definitions : le << nombre de tours specifique >> des praticiens est
    defini DIFFEREMMENT pour les pompes et pour les turbines, il est
    DIMENSIONNEL, et les auteurs le qualifient de << tradition regrettable >>,
    lui preferant le coefficient de vitesse specifique, sans dimension et de
    definition unique. Exposer une fonction nommee `specific_speed()` sans
    dire laquelle des deux elle calcule reproduirait exactement l'ambiguite
    que la source denonce. La vitesse specifique est hors perimetre de la
    story 80-16 ; cette fonction ne fait que porter la raison.
    """
    return (
        "Deux notions portent le nom de vitesse specifique : le nombre de "
        "tours specifique (dimensionnel, defini differemment pour pompes et "
        "turbines) et le coefficient de vitesse specifique (sans dimension, "
        "de definition unique). TI B 4 402, p.11, recommande le second et "
        "qualifie l'usage du premier de tradition regrettable. Aucune des "
        "deux n'est implementee ici : une fonction qui ne dirait pas "
        "laquelle elle calcule reproduirait l'ambiguite."
    )
