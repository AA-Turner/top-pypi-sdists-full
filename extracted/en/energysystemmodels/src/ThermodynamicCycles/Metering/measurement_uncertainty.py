# -*- coding: utf-8 -*-
"""Incertitude d'une chaîne de mesure : loi de propagation et degrés de liberté.

Une composante (``Component``) porte les incertitudes-types d'une ou plusieurs grandeurs
d'entrée ESTIMÉES ENSEMBLE (même appareil, même série de répétitions) :

    aléatoire (common=False) : var = somme (f'_i u_i)^2
    commune   (common=True)  : var = (somme f'_i u_i)^2     (étalon ou biais partagé)

    uc^2 = somme des var ;  nu_eff = uc^4 / somme(var^2 / nu)  (Welch-Satterthwaite)
    U = k uc,  k = t de Student à 95 % pour nu_eff, ou k imposé.

Les sensibilités f'_i sont des différences centrées de la fonction de mesure.

SOURCES (``references()``)
    Neuilly 1999, PE 260, éq. 16 à 18, p. PE 260-16 à 18 (composantes aléatoire et systématique) ;
    Priel 1999, R 285, § 2.2-2.4, tableau 2, p. R 285-6 à 8 (lois a priori, k = 2) ;
    Webster 1999, chap. 4, éq. 4.12 et 4.13 (t95, troncature de nu).

VALIDATION (test/Reference/test_vb104_metering.py)
    Webster 1999, chap. 4, tableau 4.2 (six composantes) : nu 22,51 / 22,51 publié (éq. 4.30) ;
        k 2,074 / 2,074 ; U 0,4419 / 0,442 (éq. 4.32).
    Neuilly 1999, exemple 8, p. PE 260-17 : nu 4,34 / 4,3 ; k 2,692 / 2,72 ; U 0,2538 / 0,26.
    Neuilly 1999, exemple 10, p. PE 260-18 (produits, biais commun) : s 0,2723 / 0,272 ;
        nu 4,68 / 4,7 ; k 2,624 / 2,63 ; U 0,7143 / 0,72.
    Écart déclaré (-2,4 % et -0,8 % sur U) : Neuilly interpole sa table de Student entre nu = 4 et
        5, ici t est exact pour nu réel. Avec son interpolation linéaire, U arrondit à 0,26 et 0,72.
    Priel 1999, p. R 285-6 et 7 : certificat 0,006 g (k = 2) -> 0,003 g ; étalon partagé par
        deux masses, relation littérale retrouvée (pas de valeur publiée).

LIMITES : propagation au premier ordre (pas de Monte-Carlo) ; corrélation totale ou nulle à
l'intérieur d'une composante (une corrélation partielle r se décompose en une part commune
sqrt(r) u et une part indépendante sqrt(1-r) u).
"""
import math
from dataclasses import dataclass
from typing import Mapping


class UncertaintyInputError(ValueError):
    """Donnée d'incertitude inexploitable (variable inconnue, valeur négative, loi inconnue...)."""


@dataclass(frozen=True)
class Component:
    label: str
    u: Mapping[str, float]      # variable -> incertitude-type (k = 1), unité de la variable
    nu: float = math.inf        # degrés de liberté de l'estimation
    common: bool = False        # True : même erreur sur toutes les variables


@dataclass(frozen=True)
class UncertaintyResult:
    value: float
    u_c: float                  # incertitude-type composée
    nu_eff: float
    k: float                    # facteur d'élargissement
    U: float                    # incertitude élargie
    sensitivities: dict
    contributions: dict         # label -> part de la variance (somme = 1)


def standard_uncertainty(value, law, k=2.0):
    """Incertitude-type tirée d'une donnée d'appareil (Priel 1999, tableau 2 et p. R 285-7).

    law : 'classe' (±value, loi rectangulaire, value/sqrt3), 'resolution' (pas b, b/sqrt12),
    'certificat' (incertitude élargie U, U/k)."""
    if not value >= 0:
        raise UncertaintyInputError('valeur négative ou non numérique : %r' % (value,))
    if law == 'classe':
        return value / math.sqrt(3)
    if law == 'resolution':
        return value / math.sqrt(12)
    if law == 'certificat':
        if not k > 0:
            raise UncertaintyInputError("k doit être > 0 pour lire un certificat")
        return value / k
    raise UncertaintyInputError("loi %r inconnue : 'classe', 'resolution' ou 'certificat'" % (law,))


def student_95(nu, truncate=False):
    """t de Student bilatéral à 95 %. ``truncate`` : nu ramené à l'entier inférieur (Webster éq. 4.12)."""
    if truncate and math.isfinite(nu):
        nu = math.floor(nu)
    if not nu >= 1:
        raise UncertaintyInputError('degrés de liberté < 1 (%r) : t de Student non défini ici' % (nu,))
    from scipy.stats import norm, t
    return float(norm.ppf(0.975) if math.isinf(nu) else t.ppf(0.975, nu))


def propagate(f, values, components, k=None, truncate=False):
    """Propage ``components`` à travers ``f(**values)`` ; renvoie un ``UncertaintyResult``.

    k : facteur d'élargissement imposé ; None -> Student à 95 % sur nu_eff."""
    values = dict(values)
    if not components:
        raise UncertaintyInputError("aucune composante d'incertitude")
    labels = [c.label for c in components]
    if len(set(labels)) != len(labels):
        raise UncertaintyInputError('deux composantes portent le même nom')
    step = {}
    for c in components:
        if not c.nu > 0:
            raise UncertaintyInputError('%s : degrés de liberté <= 0' % c.label)
        for name, u in c.u.items():
            if name not in values:
                raise UncertaintyInputError('%s : variable %r absente du modèle' % (c.label, name))
            if not (u >= 0 and math.isfinite(u)):
                raise UncertaintyInputError('%s : incertitude-type invalide pour %r' % (c.label, name))
            step[name] = max(step.get(name, 0.0), u)
    y = f(**values)
    sens = {}
    for name, u in step.items():
        # pas = 1 % de l'incertitude-type : reste dans la plage où la mesure est crédible
        d = 0.01 * u
        sens[name] = 0.0 if d == 0 else (
            f(**{**values, name: values[name] + d}) - f(**{**values, name: values[name] - d})) / (2 * d)
    var = {}
    for c in components:
        terms = [sens[n] * u for n, u in c.u.items()]
        var[c.label] = sum(terms) ** 2 if c.common else sum(x * x for x in terms)
    total = sum(var.values())
    if not math.isfinite(total):
        raise UncertaintyInputError('variance non finie : le modèle ne répond pas autour du point de mesure')
    welch = sum(var[c.label] ** 2 / c.nu for c in components if math.isfinite(c.nu))
    nu_eff = total ** 2 / welch if welch > 0 else math.inf
    if k is None:
        k = student_95(nu_eff, truncate)
    elif not k > 0:
        raise UncertaintyInputError('k doit être > 0')
    uc = math.sqrt(total)
    return UncertaintyResult(y, uc, nu_eff, k, k * uc, sens,
                             {n: (v / total if total else 0.0) for n, v in var.items()})


def references():
    from ThermodynamicCycles.References import cite
    return [cite('neuilly_1999', section='5', page='PE 260-16 à PE 260-18', note='éq. 16 à 18, exemples 8 et 10'),
            cite('priel_1999', section='2.2 à 2.4', table='2', page='R 285-6 à R 285-8'),
            cite('webster_1999', chapter=4, table='4.2', note='éq. 4.12, 4.13, 4.27 à 4.32')]
