# -*- coding: utf-8 -*-
"""Pression de refoulement optimale d'un cycle CO2 transcritique (Liao & Zhao, 2000).

Un cycle au CO2 au-dessus du point critique (31,0 degC) n'a pas de condensation :
la chaleur est rejetée par refroidissement sensible à pression **supercritique**,
et le COP passe par un maximum pour une pression de refoulement donnée. Cette
pression optimale dépend du refroidisseur de gaz, de l'évaporation, et de la
façon dont le rendement du compresseur varie avec la pression.

Les deux corrélations sont celles de **Liao, Zhao & Jakobsen (2000)**, relues
dans l'article (registre ``liao_2000``), éq. (13) p. 839 et éq. (15) p. 840. Les températures sont en degC, la pression en **bar**. L'écart
type annoncé par les auteurs entre la corrélation et la simulation est
**inférieur à 1 %**.

* **Éq. (13)**, avec ``K/C`` = coefficient de sensibilité du rendement
  isentropique à la pression de refoulement (0 à 0,2), valable pour
  ``0 <= K/C <= 0,2`` ;
* **Éq. (15)**, pour un rendement isentropique **indépendant** de la pression :
  c'est le cas simplifié, et le plus employé en avant-projet.

**Ce que ce module ne fait pas** : il ne simule pas le cycle. Il donne la
pression optimale pour des températures données ; le COP se calcule ensuite avec
le modèle de cycle habituel. Il ne couvre pas non plus le mode sous-critique
(sous 31,0 degC), où le cycle redevient un cycle à condensation ordinaire.

CORRECTION (09/12/2026, demande de la loop doc -fr, article relu sur l'image
du PDF scanné, p. 839-840) : les deux équations étaient mal recopiées au codage
du 28/11/2026.
* Éq. (15) : terme constant ``(0,381 te - 9,34)`` (le code ajoutait 9,34) :
  te 0 / tc 40 donnait 120,46 bar pour 101,78 (+18,4 %).
* Éq. (13) : numérateur et dénominateurs en ``+`` pour te et K/C, second
  quotient **soustrait** (le code inversait ces signes) : te 10 / K/C 0 /
  tc 40 donnait 143,46 bar pour 99,65 (+44 %).
Erreur de recopie, pas un choix de modèle : pas d'option pour l'ancien calcul.

VALIDATION : Liao et al. 2000, Fig. 10 p. 840 (eta_is constant, éq. 15) :
tc 40 degC -> 101,78 bar à te 0 (lu ≈ 102), 99,31 bar à te 10 (lu ≈ 99) ;
éq. (13) à K/C = 0 et éq. (15) à moins de 0,4 % l'une de l'autre (les deux
sont ajustées sur la même simulation, écart type < 1 %).
Test : test/ThermodynamicCycles/Refrigeration/test_transcritical_co2.py.
"""

from __future__ import annotations

from ThermodynamicCycles.References import cite

CITATION_LIAO = cite(
    'liao_2000', page='p. 839-840',
    note="eq. (13) et (15) ; ecart type < 1 % sur la simulation")

#: Point critique du CO2, en degC -- au-dessus, pas de condensation.
T_CRITIQUE_CO2 = 31.0

#: Bornes du domaine annoncé par les auteurs (§3, p. 836).
DOMAINE = {
    'te': (-10.0, 20.0),      # degC
    'tc': (30.0, 60.0),       # degC
    'pc': (71.0, 120.0),      # bar
    'kc': (0.0, 0.2),         # sans dimension
}



def pression_optimale(te, tc, kc=None):
    """Pression de refoulement optimale (bar), Liao et al. (2000).

    Paramètres
    ----------
    te : température d'évaporation, en degC.
    tc : température de sortie du refroidisseur de gaz, en degC.
    kc : coefficient ``K/C`` de sensibilité du rendement isentropique à la
        pression (0 à 0,2). ``None`` applique l'équation (15), qui suppose le
        rendement indépendant de la pression.

    Rend un dict avec la pression, le numéro d'équation et les réserves.
    """
    avertissements = []
    if tc < T_CRITIQUE_CO2:
        avertissements.append(
            "tc = %.1f degC sous le point critique du CO2 (%.1f degC) : le cycle "
            "est SOUS-critique, ces correlations ne s'appliquent pas"
            % (tc, T_CRITIQUE_CO2))
    if not DOMAINE['te'][0] <= te <= DOMAINE['te'][1]:
        avertissements.append(
            "te = %.1f degC hors du domaine publie [-10 ; 20] degC" % te)
    if not DOMAINE['tc'][0] <= tc <= DOMAINE['tc'][1]:
        avertissements.append(
            "tc = %.1f degC hors du domaine publie [30 ; 60] degC" % tc)

    if kc is None:
        p = (2.778 - 0.0157 * te) * tc + (0.381 * te - 9.34)
        equation = 15
    else:
        if not DOMAINE['kc'][0] <= kc <= DOMAINE['kc'][1]:
            raise ValueError(
                "K/C = %r hors de [0 ; 0,2] : l'equation (13) n'est publiee que "
                "sur cet intervalle" % (kc,))
        a_num = 2.7572 + 0.1304 * te - 3.072 * kc
        a_den = 1.0 + 0.0538 * te + 0.1606 * kc
        b_num = 8.7946 + 0.02605 * te - 105.48 * kc
        b_den = 1.0 + 0.05163 * te + 0.2212 * kc
        p = (a_num / a_den) * tc - b_num / b_den
        equation = 13

    if not DOMAINE['pc'][0] <= p <= DOMAINE['pc'][1]:
        avertissements.append(
            "p_opt = %.1f bar sort du domaine simule [71 ; 120] bar" % p)
    return {
        'p_opt_bar': p, 'equation': equation,
        'avertissements': avertissements, 'citations': [CITATION_LIAO],
    }
