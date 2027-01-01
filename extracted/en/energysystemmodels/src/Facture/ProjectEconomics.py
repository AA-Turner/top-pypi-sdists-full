# -*- coding: utf-8 -*-
"""Rentabilité d'un projet : VAN, TRI, temps de retour, facteur d'annuité.

Fonctions courtes, appelables en une ligne, sans nœud ni état :

>>> from Facture.ProjectEconomics import npv, irr
>>> flux = [-100, 50, 43.70, 46.22, 43.53, 41.92, 41.92, 40.71, 39.50, 39.50, 39.50]
>>> round(npv(flux, 0.12), 2)
146.4
>>> round(irr(flux) * 100, 2)
44.35

Source **primaire** : Towler & Sinnott, *Chemical Engineering Design*, 3e éd.
(2022), ch.9 « Economic evaluation of projects » (clé ``towler_sinnott_2022``) :

* éq. (9.20) VAN = Σ CFₙ / (1 + i)ⁿ, l'année 0 n'étant pas actualisée ;
* éq. (9.21) TRI (« DCFROR », « IRR ») : taux i' qui annule la VAN, « trouvé par
  essais successifs » (p.319) — ici par **dichotomie**, qui ne peut pas diverger ;
* éq. (9.15) temps de retour simple = investissement / flux annuel moyen ;
* éq. (9.26) facteur d'annuité ACCR = i(1 + i)ⁿ / ((1 + i)ⁿ − 1).

Convention des flux : ``cash_flows[n]`` est le flux **net** de l'année ``n``,
``n = 0`` étant l'investissement initial (négatif). C'est la convention du
tableau de l'Exemple 9.4, et **pas** celle de la fonction ``NPV`` d'Excel, qui
actualise dès le premier élément (Towler & Sinnott le signalent p.320).

Validation : l'Exemple 9.4 (p.320) est retrouvé tel qu'imprimé — VAN à 12 %
146,398 M$ pour **146,40**, TRI 44,348 % pour **44,35 %** — ainsi que les douze
valeurs de la Table 9.3 (ACCR) et les Exemples 9.3 (2,62 ans) et 9.6 (0,277).
Second ouvrage (23/12/2026, ``test/Reference/test_vb132_project_economics.py``) :
Petrides, Sapidou & Calandranis, *Biotechnology and Bioengineering* 48 (1995) 529-541, Table VIII
p. 539 (page 11 du PDF), insuline, 15 ans, k$ : VAN 269 088 / 218 628 / 176 927 à
8 / 10 / 12 %, retrouvées à l'unité ; TRI 30,58 % pour 30,5 % imprimé ; annuité
des deux emprunts 10 277 k$. ⚠️ Ce tableau compte sa PREMIÈRE année comme année 0
(non actualisée), comme ``npv`` ; actualiser dès la première année la diviserait par 1 + i.

Refus explicites (aucun repli silencieux) : flux vide ou non fini, taux
≤ −100 %, flux sans changement de signe (pas de TRI), plusieurs changements de
signe (TRI possiblement multiples : la dichotomie en rendrait un au hasard),
aucun changement de signe de la VAN dans l'intervalle de recherche.
"""

import math

from ThermodynamicCycles.References import cite

__all__ = [
    'ProjectEconomicsError', 'npv', 'irr', 'simple_payback',
    'annual_capital_charge_ratio', 'SOURCES',
]

#: Citations des formules du module.
SOURCES = {
    'npv': cite('towler_sinnott_2022', chapter=9, section='9.6.2', page=318,
                note='eq.(9.20)'),
    'irr': cite('towler_sinnott_2022', chapter=9, section='9.6.3', page=319,
                note='eq.(9.21), DCFROR'),
    'simple_payback': cite('towler_sinnott_2022', chapter=9, section='9.5.1',
                           page=316, note='eq.(9.15)'),
    'accr': cite('towler_sinnott_2022', chapter=9, section='9.7.1', page=323,
                 note='eq.(9.26)'),
    'example_9_4': cite('towler_sinnott_2022', chapter=9, page=320,
                        note='Example 9.4 : VAN 12 % = 146,40 ; DCFROR 44,35 %'),
}


class ProjectEconomicsError(ValueError):
    """Calcul économique impossible ou ambigu : jamais de valeur rendue en silence."""


def _flux(cash_flows):
    flux = [float(c) for c in cash_flows]
    if not flux:
        raise ProjectEconomicsError("aucun flux de trésorerie fourni")
    if not all(math.isfinite(c) for c in flux):
        raise ProjectEconomicsError(f"flux non fini : {flux}")
    return flux


def _taux(rate):
    rate = float(rate)
    if not math.isfinite(rate) or rate <= -1.0:
        raise ProjectEconomicsError(
            f"taux d'actualisation {rate!r} invalide : il doit être fini et > -1 (-100 %)")
    return rate


def npv(cash_flows, rate):
    """Valeur actuelle nette, éq. (9.20) de Towler & Sinnott.

    ``cash_flows[0]`` (année 0) n'est pas actualisé ; ``rate`` en fraction
    (0,12 pour 12 %).
    """
    flux = _flux(cash_flows)
    rate = _taux(rate)
    return sum(c / (1.0 + rate) ** n for n, c in enumerate(flux))


def _changements_de_signe(flux):
    signes = [c > 0 for c in flux if c != 0]
    return sum(1 for a, b in zip(signes, signes[1:]) if a != b)


def irr(cash_flows, low=-0.99, high=10.0, tol=1e-10, max_iter=200):
    """Taux de rentabilité interne (DCFROR), éq. (9.21), par dichotomie.

    Cherche le taux qui annule la VAN entre ``low`` et ``high`` (fractions).
    Lève ``ProjectEconomicsError`` si le TRI n'existe pas ou n'est pas unique
    (règle de Descartes : un seul changement de signe des flux garantit au plus
    une racine positive du polynôme en 1/(1+i)), ou si la VAN ne change pas de
    signe dans l'intervalle.
    """
    flux = _flux(cash_flows)
    changements = _changements_de_signe(flux)
    if changements == 0:
        raise ProjectEconomicsError(
            "les flux ne changent jamais de signe : le TRI n'existe pas")
    if changements > 1:
        raise ProjectEconomicsError(
            f"les flux changent {changements} fois de signe : le TRI peut ne pas "
            "être unique, la dichotomie n'en rendrait qu'un — utiliser la VAN")
    low, high = _taux(low), _taux(high)
    if not low < high:
        raise ProjectEconomicsError(f"intervalle de recherche vide : [{low}, {high}]")
    f_low, f_high = npv(flux, low), npv(flux, high)
    if f_low == 0.0:
        return low
    if f_high == 0.0:
        return high
    if (f_low > 0) == (f_high > 0):
        raise ProjectEconomicsError(
            f"la VAN ne change pas de signe entre {low:.2%} ({f_low:.6g}) et "
            f"{high:.2%} ({f_high:.6g}) : TRI hors de l'intervalle de recherche")
    for _ in range(max_iter):
        mid = 0.5 * (low + high)
        f_mid = npv(flux, mid)
        if f_mid == 0.0 or (high - low) < tol:
            return mid
        if (f_mid > 0) == (f_low > 0):
            low, f_low = mid, f_mid
        else:
            high = mid
    raise ProjectEconomicsError(
        f"dichotomie non convergée en {max_iter} itérations "
        f"(intervalle restant {high - low:.3g}, tolérance {tol:.3g})")


def simple_payback(investment, annual_cash_flow):
    """Temps de retour simple (années), éq. (9.15) : investissement / flux annuel.

    Un flux annuel nul ou négatif ne rembourse jamais l'investissement : refus,
    pas d'infini rendu en silence.
    """
    investment, annual_cash_flow = float(investment), float(annual_cash_flow)
    if not (math.isfinite(investment) and math.isfinite(annual_cash_flow)):
        raise ProjectEconomicsError("investissement ou flux annuel non fini")
    if investment < 0:
        raise ProjectEconomicsError(
            f"investissement négatif ({investment}) : le saisir en valeur positive")
    if annual_cash_flow <= 0:
        raise ProjectEconomicsError(
            f"flux annuel {annual_cash_flow} ≤ 0 : l'investissement n'est jamais remboursé")
    return investment / annual_cash_flow


def annual_capital_charge_ratio(rate, years):
    """Facteur d'annuité (ACCR), éq. (9.26) : i(1+i)ⁿ / ((1+i)ⁿ − 1).

    À taux nul, la limite vaut 1/n (remboursement linéaire sans intérêt).
    """
    rate = _taux(rate)
    if int(years) != years or years < 1:
        raise ProjectEconomicsError(f"durée {years!r} invalide : entier ≥ 1 attendu")
    if rate == 0.0:
        return 1.0 / years
    facteur = (1.0 + rate) ** years
    return rate * facteur / (facteur - 1.0)
