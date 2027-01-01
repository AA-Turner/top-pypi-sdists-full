"""Equilibrage aeraulique : pertes a ajouter, positions de registre, bouclage.

CE QUE CE MODULE PRODUIT, DIT PAR LA NORME
-------------------------------------------
ANSI/ASHRAE Standard 111-2024, *Measurement, Testing, Adjusting and Balancing
of Building HVAC Systems*, distingue deux gestes :

    << Project specifications referencing this standard [...] shall utilize
       PREDETERMINED CALCULATIONS for estimating balancing device settings
       (PRESET METHOD) coupled with direct field reading and adjustment
       procedures (PROPORTIONAL METHOD). >>

Ce module produit la **preset method** : les reglages previsionnels. Il ne
remplace pas la mise en service sur site, qui reste la proportional method.

ET LE PRINCIPE EST LE MEME DES DEUX COTES DE LA SOURCE
-------------------------------------------------------
    << The basis of PROPORTIONAL BALANCING methods is that ALL heat transfer
       fluid flow paths have THE SAME FLUID HEAD LOSS with respect to the
       pump serving their system. >>          -- ANSI/ASHRAE 111-2024

C'est exactement le critere du cours MFA Ch2 (p.25, §2.4), enonce cote
ventilateur : un cours de BTS et une norme ANSI disent la meme chose.

⚠️ MAIS LE CRITERE GENERAL N'EST PAS `dp_i = cte`. Le cours pose la condition
explicitement : << SI les ambiances interieures I1, I2 et I3 sont a la meme
pression ALORS l'installation est equilibree s'il y a egalite des pertes de
charge des 3 circuits >>. En local en depression ou en surpression, egaliser
les seules pertes de charge donne un reseau FAUX. Le critere general est
`dp_i + P_Ii = cte` -- d'ou le parametre `room_pressures_pa`.

ON NE PEUT QU'AJOUTER
---------------------
    << sachant que L'ON NE PEUT QUE RAJOUTER des pertes de charge aux circuits
       a l'aide des registres (CAR OUVERTS AU MAXIMUM A L'ORIGINE), il faudra
       donc CONSERVER LA VALEUR MAXIMUM des 3 circuits. >>
                                              -- MFA Ch2, p.25, §2.4

Une perte ajoutee negative est donc un bug, pas un resultat.

QUAND L'EQUILIBRAGE N'EST PAS LE BON GESTE
-------------------------------------------
    << When system unbalance is greater than about 30%, it is recommended
       that balance be improved by CHANGING DUCT SIZE, and/or fittings [...] >>
                     -- ASHRAE Handbook-Fundamentals 2021 SI, ch.21, p.21.19

Au-dela de 30 %, on reprend les diametres ; on ne compense pas au registre.
`verify_balance()` le signale.
"""

import math
from dataclasses import dataclass
from typing import Dict

from ThermodynamicCycles.Aeraulic import ashrae_fittings


# Tolerance de debit par defaut.
#   << Required flow tolerance shall allow flow deviation of NO GREATER THAN
#      +/-10% fluid terminal flow. >>   -- ANSI/ASHRAE 111-2024
# La norme donne aussi le critere physique dont ce chiffre decoule : la
# tolerance se calcule depuis la caracteristique normalisee d'echange de la
# batterie, en visant 95 a 97 % du transfert. +/-10 % est le PLAFOND.
FLOW_TOLERANCE = 0.10
FLOW_TOLERANCE_SOURCE = 'ANSI/ASHRAE Standard 111-2024'

# Seuil au-dela duquel ASHRAE recommande de reprendre les diametres.
UNBALANCE_THRESHOLD = 0.30

# Les QUATRE niveaux de reglage d'une installation (MFA Ch2, p.27-28, §2.4).
# ⚠️ LE NIVEAU 4 N'EQUILIBRE RIEN : il cale le point de fonctionnement du
# ventilateur sur le reseau deja equilibre. Le confondre avec les trois autres
# ferait compter deux fois la meme perte.
ADJUSTMENT_LEVELS = (
    {'level': 1, 'organ': 'organe de reglage des unites terminales',
     'balances': True},
    {'level': 2, 'organ': 'clapet ou registre de dosage des derivations',
     'balances': True},
    {'level': 3, 'organ': 'clapet ou registre de dosage des branches principales',
     'balances': True},
    {'level': 4, 'organ': 'registre de depart (calage du ventilateur)',
     'balances': False},
)

# Plages reglables des registres du ch.34, par code et par geometrie.
# L'axe geometrique est celui de la table ; il est passe par `geometry`.
_REGISTRES = {
    'CD9-1': 'D_over_Do',
    'CR9-1': 'H_over_W',
    'CR9-3': 'L_over_R',
    'CR9-4': 'L_over_R',
}


@dataclass
class BranchState:
    """Etat d'une branche pour l'equilibrage aeraulique."""

    name: str
    delta_p_pa: float


def required_register_losses(branch_losses_pa, room_pressures_pa=None):
    """Calcule la perte a ajouter par registre pour equilibrer les branches.

    Principe du cours : conserver la branche la plus penalisante, puis ajouter
    des pertes sur les autres jusqu'a egaliser DeltaP.

    `room_pressures_pa` (story 80-9, OPTIONNEL, defaut None = comportement
    anterieur bit a bit) : pression du local desservi par chaque branche. Le
    critere devient alors `dp_i + P_Ii = cte`, qui est le critere GENERAL du
    cours -- l'egalite des seules pertes de charge n'en est le cas particulier
    que si toutes les ambiances sont a la meme pression (MFA Ch2, p.25).

    PROPRIETE UTILE ET TESTEE : le resultat est INVARIANT par ajout d'une
    perte commune a toutes les branches. Le cours s'en sert pour << supprimer >>
    les troncons communs et equilibrer de D plutot que de A (MFA Ch2, p.26).
    """
    if not branch_losses_pa:
        return {}

    if room_pressures_pa:
        totaux = dict(
            (nom, float(perte) + float(room_pressures_pa.get(nom, 0.0)))
            for nom, perte in branch_losses_pa.items())
    else:
        totaux = dict((nom, float(perte))
                      for nom, perte in branch_losses_pa.items())

    max_loss = max(totaux.values())
    out = {}
    for name in branch_losses_pa:
        out[name] = max(0.0, max_loss - totaux[name])
    return out


def xi_from_added_loss(added_loss_pa: float, rho: float, velocity_m_s: float) -> float:
    """Convertit une perte cible en coefficient xi de registre.

    DeltaP = xi * rho * v^2 / 2  =>  xi = 2*DeltaP/(rho*v^2)
    """
    if added_loss_pa <= 0:
        return 0.0
    if rho <= 0:
        raise ValueError('rho doit etre > 0')
    if velocity_m_s <= 0:
        raise ValueError('velocity_m_s doit etre > 0')
    return 2.0 * added_loss_pa / (rho * velocity_m_s**2)


def kt_from_flow_and_dp(qv_m3_h: float, delta_p_pa: float) -> float:
    """Coefficient Kt equivalent IRIS a partir d'un point de fonctionnement.

    Loi utilisee : Qv[l/s] = Kt * sqrt(DeltaP[Pa])
    """
    if qv_m3_h <= 0:
        raise ValueError('qv_m3_h doit etre > 0')
    if delta_p_pa <= 0:
        raise ValueError('delta_p_pa doit etre > 0')

    qv_l_s = qv_m3_h / 3.6
    return qv_l_s / (delta_p_pa ** 0.5)


def _co(code, theta_deg, geometry):
    """Coefficient du registre a un angle donne, ou None s'il est FERME."""
    variables = dict(geometry)
    variables['theta'] = float(theta_deg)
    try:
        return ashrae_fittings.coefficient(code, **variables)['value']
    except ashrae_fittings.ClosedFittingError:
        return None


def register_setting_from_xi(xi_required, register_type='CD9-1', **geometry):
    """Position de registre a partir du coefficient requis (story 80-9).

    Rend un dictionnaire : `position`, `unit`, `law`, `status`, `citation`,
    `xi_min`, `xi_max`.

    `status` vaut :
        'ok'           la position existe dans la plage tabulee
        'oversized'    xi requis INFERIEUR au xi du registre GRAND OUVERT
        'insufficient' xi requis superieur au plus grand xi tabule ouvert
        'closed'       le registre devrait etre ferme (debit nul)

    🔴 DEUX CAS D'ECHEC DISTINCTS, ET LE PLUS COURANT N'EST PAS CELUI QU'ON
    ATTEND. La story n'anticipe que le registre << insuffisant >>. Mais un
    registre GRAND OUVERT n'a pas un coefficient nul : 0.19 pour un papillon
    rond, 0.52 pour des lames opposees. Si l'equilibrage demande MOINS que
    cela, le registre est SURDIMENSIONNE -- et c'est ce cas qui explique
    qu'un reseau ne s'equilibre pas alors que << tous les registres sont
    ouverts >>.

    Un `status` plutot qu'une exception : un registre hors plage est une
    information de CONCEPTION, pas une erreur de calcul. Meme principe que
    `duct_sizes.velocity_status()`.

    L'INVERSION EST BIEN POSEE : la story 80-7 a etabli que le coefficient est
    croissant en theta sur ces tables. Une fonction monotone est inversible et
    son inverse est unique dans la plage tabulee -- une dichotomie suffit,
    aucun solveur, aucune dependance nouvelle.

    *Tables : ASHRAE Handbook-Fundamentals 2001 (SI), ch.34, CD9-1 p.34.32 ;
    CR9-1, CR9-3, CR9-4 p.34.58. Loi IRIS : MFA Ch2, p.18, §2.2.2.*
    """
    xi = float(xi_required)

    if str(register_type).strip().lower() == 'iris':
        # L'IRIS ne se decrit pas par un angle mais par son Kt, et la loi est
        # ANALYTIQUE : aucune table a inverser.
        return {'position': None, 'unit': None, 'status': 'ok',
                'law': 'Qv [l/s] = Kt . sqrt(dp) ; xi = 2.dp/(rho.V^2)',
                'citation': 'MFA Ch2 << Distribution de l\'air >>, p.18, §2.2.2',
                'xi_min': None, 'xi_max': None}

    code = str(register_type).strip().upper()
    if code not in _REGISTRES:
        raise ValueError(
            "registre %r inconnu : attendu 'iris' ou l'un de %s."
            % (register_type, sorted(_REGISTRES)))

    axe = _REGISTRES[code]
    if axe not in geometry:
        raise ValueError(
            "le registre %r est tabule en %r : fournir %s=... (ex. %s=0.5)."
            % (code, axe, axe, axe))
    geometrie = {axe: float(geometry[axe])}

    citation = ashrae_fittings.citation(code)

    # Bornes reelles de la plage REGLABLE : le plus grand angle tabule qui ne
    # soit pas la fermeture. La sentinelle 99999 n'est pas un coefficient.
    table = ashrae_fittings.get_fitting(code)['tables'][0]
    angles = [float(a) for a in table['columns']]
    xi_min = _co(code, angles[0], geometrie)
    theta_max = None
    xi_max = None
    for theta in reversed(angles):
        valeur = _co(code, theta, geometrie)
        if valeur is not None:
            theta_max, xi_max = theta, valeur
            break

    if xi_min is None or xi_max is None:
        return {'position': None, 'unit': 'degre', 'status': 'closed',
                'law': 'Co = f(theta)', 'citation': str(citation),
                'xi_min': xi_min, 'xi_max': xi_max}

    if xi < xi_min:
        return {'position': angles[0], 'unit': 'degre', 'status': 'oversized',
                'law': 'Co = f(theta)', 'citation': str(citation),
                'xi_min': xi_min, 'xi_max': xi_max}
    if xi > xi_max:
        return {'position': theta_max, 'unit': 'degre',
                'status': 'insufficient', 'law': 'Co = f(theta)',
                'citation': str(citation), 'xi_min': xi_min, 'xi_max': xi_max}

    # Dichotomie sur theta : la fonction est croissante et continue par
    # morceaux entre les noeuds tabules.
    bas, haut = angles[0], theta_max
    for _ in range(60):
        milieu = 0.5 * (bas + haut)
        valeur = _co(code, milieu, geometrie)
        if valeur is None or valeur > xi:
            haut = milieu
        else:
            bas = milieu
    return {'position': 0.5 * (bas + haut), 'unit': 'degre', 'status': 'ok',
            'law': 'Co = f(theta)', 'citation': str(citation),
            'xi_min': xi_min, 'xi_max': xi_max}


def verify_balance(branch_losses_pa, register_losses_pa, target_flows_m3_s=None,
                   tolerance=FLOW_TOLERANCE, room_pressures_pa=None):
    """Boucle l'equilibrage : verifie l'egalite obtenue et les debits (AC4).

    Rend un dictionnaire :
        `balanced`         True si toutes les branches sont a la meme charge
        `total_pa`         charge commune obtenue
        `residual_pa`      ecart residuel PAR BRANCHE
        `flows_m3_s`       debits recalcules a charge commune imposee
        `flow_deviation`   ecart relatif au debit vise, PAR BRANCHE
        `flags`            signalements, jamais bloquants

    🔴 LES DEBITS SONT REELLEMENT RECALCULES, PAS SEULEMENT CONTROLES.
    A reglages figes, les debits SE REDISTRIBUENT : ajouter un coefficient sur
    une branche change le partage. Verifier que `dp_i + dp_reg,i` est constant
    ne prouve donc rien de plus que ne le fait deja le calcul des pertes -- et
    l'<< ecart residuel par branche >> que l'AC4 demande n'existerait pas.

    Ce n'est PAS le solveur de reseau que le garde-fou de la story exclut :
    celui-la vise un reseau MAILLE. Ici la topologie est un faisceau de
    branches PARALLELES a charge commune -- une seule inconnue scalaire, une
    fonction monotone, une dichotomie. Le solveur maille reste hors sujet.

    Modele de branche : `dp_i = k_i . Q_i^2`, avec `k_i` identifie sur le point
    de fonctionnement vise. C'est la loi quadratique usuelle d'un reseau.

    PERTES A DONNER : `branch_losses_pa` doit etre comptee DEPUIS LA DERIVATION
    COMMUNE. `k_i` porte sur toute la perte fournie, avec le seul debit de la
    branche : si un troncon commun y est inclus (perte de chemin complet, ex.
    `DuctSizing.path_total_pressure`), sa perte est traitee comme si elle
    variait avec le debit de cette branche, alors qu'elle depend du debit
    total. Les charges et `residual_pa` restent justes (le troncon commun
    s'ajoute a toutes), mais `flows_m3_s` et `flow_deviation` sont faux et le
    desequilibre relatif est sous-estime.
    """
    flags = []
    if not branch_losses_pa:
        return {'balanced': True, 'total_pa': 0.0, 'residual_pa': {},
                'flows_m3_s': {}, 'flow_deviation': {}, 'flags': flags}

    pertes = dict((n, float(v)) for n, v in branch_losses_pa.items())
    registres = dict((n, float(register_losses_pa.get(n, 0.0)))
                     for n in pertes)
    pressions = dict((n, float((room_pressures_pa or {}).get(n, 0.0)))
                     for n in pertes)

    charges = dict((n, pertes[n] + registres[n] + pressions[n]) for n in pertes)
    reference = max(charges.values())
    residuel = dict((n, reference - charges[n]) for n in pertes)
    equilibre = all(abs(v) <= 1e-9 for v in residuel.values())

    # Le desequilibre INITIAL, celui qui decide si l'equilibrage est le bon
    # geste ou s'il faut reprendre les diametres.
    brut = max(pertes.values())
    if brut > 0:
        desequilibre = (brut - min(pertes.values())) / brut
        if desequilibre > UNBALANCE_THRESHOLD:
            flags.append(
                'desequilibre initial de %.0f %% : au-dela de %.0f %%, ASHRAE '
                'recommande de reprendre les DIAMETRES plutot que d\'ajouter '
                'des registres (Fundamentals 2021 SI, ch.21, p.21.19)'
                % (100.0 * desequilibre, 100.0 * UNBALANCE_THRESHOLD))

    debits = {}
    ecarts = {}
    if target_flows_m3_s:
        # k_i identifie sur le point vise, puis debit reel a charge commune.
        for nom in pertes:
            q_cible = float(target_flows_m3_s.get(nom, 0.0))
            if q_cible <= 0 or pertes[nom] <= 0:
                debits[nom] = q_cible
                ecarts[nom] = 0.0
                continue
            k = pertes[nom] / (q_cible ** 2)
            disponible = reference - registres[nom] - pressions[nom]
            debits[nom] = math.sqrt(disponible / k) if disponible > 0 else 0.0
            ecarts[nom] = (debits[nom] - q_cible) / q_cible
            if abs(ecarts[nom]) > tolerance:
                flags.append(
                    'branche %r : ecart de debit de %+.1f %%, hors de la '
                    'tolerance de +/-%.0f %% (%s)'
                    % (nom, 100.0 * ecarts[nom], 100.0 * tolerance,
                       FLOW_TOLERANCE_SOURCE))

    return {'balanced': equilibre, 'total_pa': reference,
            'residual_pa': residuel, 'flows_m3_s': debits,
            'flow_deviation': ecarts, 'flags': flags}
