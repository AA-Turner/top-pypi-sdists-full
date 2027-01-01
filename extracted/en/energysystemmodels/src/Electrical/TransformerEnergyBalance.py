"""
Bilan de puissance / energetique des transformateurs (modele standard, multi-pays).

Objectif du Bilan Energetique (BE) : mettre en relief les pertes (Delta P, Delta Q)
lors du fonctionnement des transformateurs (Tr). Ces pertes dependent de la charge,
du facteur de puissance, des caracteristiques du Tr et de leur mode de fonctionnement.

Le modele de pertes est UNIVERSEL (normes CEI / IEC, valable dans tous les pays) et
s'appuie sur les seules donnees de la PLAQUE SIGNALETIQUE et de la DOCUMENTATION :

    S_n   (kVA) : puissance apparente nominale
    U1n   (V)   : tension primaire nominale            (optionnel, info)
    U2n   (V)   : tension secondaire nominale           (optionnel, info)
    I0    (%)   : courant a vide
    Ucc   (%)   : tension de court-circuit
    P0    (kW)  : pertes actives a vide  (pertes fer)
    Pcc   (kW)  : pertes actives en charge a 75 C  (pertes cuivre, a pleine charge)

La valorisation FINANCIERE des pertes est totalement OPTIONNELLE et AGNOSTIQUE au
pays : si l'on fournit un cout du kWh (`cost_active`) et/ou du kVarh (`cost_reactive`)
dans n'importe quelle devise, la classe calcule le cout des pertes dans cette meme
devise (parametre `currency`, purement indicatif). Sans cout fourni, seul le bilan
physique (kW, kVar, kWh, kVarh) est produit.

Usage minimal : caracteristiques plaque + point de charge (S_ch en kVA, ou P_ch en
kW + cos_phi), puis `calculate()`.

    >>> t = TransformerEnergyBalance(S_n=1000, P0=2.7, Pcc=78.8, Ucc=5.8, I0=2.7,
    ...                              S_ch=777.75, hours_load=5280, hours_noload=8760)
    >>> t.calculate()
    >>> t.df                 # bilan complet (pandas)
    >>> t.dP_energy_active   # pertes d'energie active sur l'annee (kWh)

Modes de fonctionnement (parametre `n` = nombre de Tr alimentant le meme jeu de barre) :
    - Chaque Tr debite sur son propre jeu de barre  -> n = 1 (un objet par depart)
    - n Tr identiques en parallele sur le meme jeu de barre -> n >= 2, S_ch = charge totale

Formules (modele standard CEI ; cf. application APRUE/Algerie, F. BOUCHAFAA 2026) :

    Pertes actives    a vide   :  dP0_tot   = n . P0
    Pertes actives    en charge:  dPch_tot  = (1/n) . Pcc . (S_ch / S_n)^2
    Pertes reactives  a vide   :  dQ0_tot   = n . (I0/100) . S_n
    Pertes reactives  en charge:  dQch_tot  = (1/n) . (Ucc/100) . (S_ch^2 / S_n)

    Pertes d'energie active   (kWh)   = dP0_tot . T0  +  dPch_tot . Tch
    Pertes d'energie reactive (kVarh) = dQ0_tot . T0  +  dQch_tot . Tch

    Cout pertes actives   Cea = dP_energy_active   . cost_active     (optionnel)
    Cout pertes reactives Cer = dQ_energy_reactive . cost_reactive   (optionnel)
    Cout total            Cet = Cea + Cer

Avec T0 = heures de fonctionnement a vide (defaut 8760 h/an) et
Tch = heures de fonctionnement en charge (defaut 8760 h/an). Quand T0 = Tch = 8760,
on retrouve la formule simplifiee des supports (bracket . 8760).

NOMBRE ÉCONOMIQUE EN SERVICE (option ``n_installed``, 24/12/2026) : parmi ``n_installed`` transformateurs identiques,
combien laisser sous tension pour la charge S_ch ? Chaque appareil ajouté coûte ses pertes à vide et réduit les pertes en
charge. À k ou k + 1 appareils, les pertes annuelles sont égales pour la charge

    S(k -> k+1) = S_n . racine( k (k + 1) . a0 / ac )      a0 = P0 . T0 ; ac = Pcc . Tch

Avec un prix de l'énergie active, a0 et ac sont des coûts : a0 = (P0 . cost_active + Q0 . cost_reactive) . T0, de même
pour ac. Le couplage est imposé plus tôt, à k . S_n, si le seuil dépasse la puissance installée en service.
Cette formule se déduit des pertes ci-dessus ; aucun ouvrage de la bibliothèque ne la publie avec un exemple chiffré.

CONTRÔLE DE LA PLAQUE : la chute ohmique u_R = 100 . Pcc / S_n (%) ne peut pas dépasser Ucc, car Ucc² = u_R² + u_X².
Une plaque qui ne le respecte pas déclenche un ``TransformerImpedanceWarning`` ; le calcul continue.

SOURCES (``references()``), pages du PDF : Hughes 2012, p. 683-685 ; Hofmann 2012, p. 49 et 55 ; Krarti 2011, p. 127-128.

VALIDATION (test/Reference/test_vb164_transformateurs_moteurs.py), calculé / publié :
    Hughes ex. 32.6 p. 683-684, 500 kVA, cos phi 0,8 : pertes 6,74 / 6,74 kW à pleine charge, 3,86 / 3,86 à demi-charge ;
    Hughes ex. 32.7 p. 685 : rendement maximal à 434,7 / 433 kVA (433,4 avec les 3,86 kW que le livre reprend) ;
    Hofmann p. 49, 500 kVA, 300 kW : 5 558 / 5 558 W à cos phi 0,7 ; 3 310 / 3 310 W à cos phi 1 ; gain 3 957 / 3 956 kWh/an ;
    Hofmann p. 55, 2 500 kVA : u_R 0,96 / 0,96 % ; u_X 5,92 / 5,92 % ; table 3.1, 5 tailles : u_X à 0,01 point près ;
    Krarti ex. 5.5 p. 127-128, 500 kVA, 99 -> 99,5 % : 5 710 / 5 710 et 10 964 / 10 964 kWh/an.
ERREURS DE LIVRE :
    Hughes ex. 32.7 : les pertes Joule passent de 3,84 kW (ex. 32.6) à 3,86 kW, total à demi-charge recopié ;
    Hofmann table 3.1, 160 kVA : u_R imprimé 1,43 % ; 2,35 kW / 160 kVA = 1,47 %, la valeur qui donne le u_X imprimé ;
    exercice de formation (Algérie) repris plus haut, Pcc = 78,8 kW pour 1 000 kVA et Ucc = 5,8 % : impossible (u_R = 7,88 %).

LIMITES du nombre économique : appareils identiques, charge constante S_ch pendant Tch, appareil arrêté HORS TENSION ;
la réserve en cas de panne, l'usure des disjoncteurs et l'appel de courant à la remise sous tension ne sont pas comptés.
"""

import math
import warnings

import pandas as pd

# Duree annuelle de reference (un Tr sous tension toute l'annee)
HOURS_PER_YEAR = 8760.0


def average_energy_cost(posts, unit_scale=1.0, period_hours=24.0):
    """Cout moyen de l'energie a partir de postes horaires (tarif a postes / time-of-use).

    cost_moyen = Somme( prix_unitaire(poste) * duree(poste) ) / period_hours * unit_scale

    Utile pour calculer un cout moyen pondere du kWh (ou du kVarh) a partir d'une
    grille tarifaire a postes horaires, quel que soit le pays. La somme des durees
    des postes doit couvrir la periode de reference (`period_hours`, 24 h par defaut).

    Args:
        posts (list[tuple]): liste de (prix_unitaire, duree_heures) par poste.
        unit_scale (float): conversion d'unite du prix appliquee au resultat.
            Defaut 1.0 (aucune conversion). Exemple : prix donnes en centimes /
            sous-unite de la devise -> passer unit_scale=0.01 pour obtenir l'unite
            principale (ex. cDA -> DA, cents -> euros).
        period_hours (float): duree de reference de la moyenne (24 h par defaut).

    Returns:
        float: cout moyen unitaire de l'energie (devise / kWh ou devise / kVarh).

    Raises:
        ValueError: si la somme des durees des postes ne vaut pas
            ``period_hours`` (CORRIGE LE 28/09/2026 : une grille incomplete ou
            qui deborde donnait une moyenne fausse sans message).
    """
    posts = list(posts)
    duree = sum(hours for _, hours in posts)
    if not math.isclose(duree, period_hours, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError(
            f"average_energy_cost : les postes couvrent {duree:g} h, pas "
            f"period_hours = {period_hours:g} h. La moyenne ponderee serait "
            "fausse : completez la grille ou ajustez period_hours."
        )
    total = sum(price * hours for price, hours in posts)
    return total / period_hours * unit_scale


class TransformerOverloadWarning(UserWarning):
    """Charge par transformateur superieure a sa puissance nominale S_n."""


class TransformerImpedanceWarning(UserWarning):
    """Plaque impossible : la chute ohmique 100 . Pcc / S_n dépasse la tension de court-circuit Ucc."""


def references():
    """Citations du contrôle de plaque, de la charge de rendement maximal et des cas de validation."""
    from ThermodynamicCycles.References import cite
    return (cite('hughes_hiley_2012', chapter='32', page='683-685 (PDF)', note='éq. 32.19, Examples 32.6 et 32.7'),
            cite('hofmann_schlabbach_just_2012', chapter='3', table='3.1', page='49 et 55 (PDF)',
                 note='pertes selon cos phi ; u_R et u_X depuis Pk et uk'),
            cite('krarti_2011', chapter='5', page='127-128 (PDF)', note='Example 5.5'))


# Alias historique (compatibilite)
average_kwh_cost = average_energy_cost


class TransformerEnergyBalance:
    """Bilan de puissance et energetique d'un (ou n) transformateur(s).

    Donnees d'entree (plaque signaletique / documentation) :
        S_n  (kVA) : puissance apparente nominale.
        P0   (kW)  : pertes actives a vide (pertes fer).
        Pcc  (kW)  : pertes actives en charge a 75 C (pertes cuivre, pleine charge).
        Ucc  (%)   : tension de court-circuit.
        I0   (%)   : courant a vide.
        U1n, U2n (V) : tensions primaire/secondaire nominales (optionnel, informatif).
        f    (Hz)  : frequence (optionnel, informatif).

    Point de fonctionnement :
        S_ch (kVA) : puissance apparente de charge totale. A defaut, fournir
                     P_ch (kW) + cos_phi : alors S_ch = P_ch / cos_phi.
        n          : nombre de Tr identiques alimentant le jeu de barre (defaut 1).
                     n = 1 : chaque Tr sur son propre depart.
                     n >= 2 : Tr en parallele, S_ch = charge totale du jeu de barre.
        hours_load   (Tch) : heures de fonctionnement en charge (defaut 8760).
        hours_noload (T0)  : heures de fonctionnement a vide   (defaut 8760).

    Valorisation financiere (OPTIONNELLE, toute devise) :
        cost_active   : cout moyen de l'energie active   (devise/kWh).
        cost_reactive : cout moyen de l'energie reactive (devise/kVarh).
        currency      : libelle de la devise (indicatif, defaut "").
        Si aucun cout n'est fourni, seul le bilan physique est calcule.

    Surcharge (charge par Tr > S_n, taux_charge > 100 %) :
        on_overload : "warn" (defaut) emet un ``TransformerOverloadWarning`` ;
                      "raise" leve ``ValueError``.
        Le modele de pertes en charge (Pcc . (S/S_n)^2) est alors EXTRAPOLE au-dela
        du regime assigne ; la tenue thermique d'une surcharge (CEI 60076-7,
        non detenue par la bibliotheque) n'est PAS evaluee. La colonne
        ``surcharge`` de `self.df` le signale. (CORRIGE LE 28/09/2026 : la
        surcharge etait calculee sans aucun message.)

    Nombre économique en service (OPTIONNEL) :
        n_installed : nombre de Tr identiques installés (>= n). Donne `n_economic`, `switching_loads` (charges de
                      couplage 1 -> 2, 2 -> 3, ... en kVA) et l'économie annuelle par rapport à `n`.
                      Critère : coût des pertes si `cost_active` est fourni, sinon énergie active perdue.

    Apres `calculate()`, les resultats sont disponibles via les attributs
    (S_ch, taux_charge, dP0_tot, dPch_tot, dQ0_tot, dQch_tot, dP_energy_active,
    dQ_energy_reactive, Cea, Cer, Cet) et via `self.df` (DataFrame d'une ligne).
    """

    INTERFACE = {
        'titre': 'Bilan énergétique de transformateur (pertes à vide et en charge)',
        'entrees': [], 'sorties': [],
        'constructeur': {'S_n': 1000.0, 'P0': 1.1, 'Pcc': 10.5, 'Ucc': 6.0, 'I0': 0.5, 'S_ch': 800.0},
        'parametres': [
            {'k': 'S_n', 'l': 'Puissance apparente nominale', 'u': 'kVA', 'defaut': None},
            {'k': 'P0', 'l': 'Pertes actives à vide', 'u': 'kW', 'defaut': None},
            {'k': 'Pcc', 'l': 'Pertes actives en charge à 75 °C', 'u': 'kW', 'defaut': None},
            {'k': 'Ucc', 'l': 'Tension de court-circuit', 'u': '%', 'defaut': None},
            {'k': 'I0', 'l': 'Courant à vide', 'u': '%', 'defaut': None},
            {'k': 'S_ch', 'l': 'Puissance apparente de la charge (ou P_ch et cos_phi)', 'u': 'kVA', 'defaut': None},
            {'k': 'P_ch', 'l': 'Puissance active de la charge', 'u': 'kW', 'defaut': None},
            {'k': 'cos_phi', 'l': 'Facteur de puissance de la charge', 'u': '-', 'defaut': None},
            {'k': 'n', 'l': 'Nombre de transformateurs en parallèle', 'u': '-', 'defaut': 1},
            {'k': 'hours_load', 'l': 'Heures de fonctionnement en charge par an', 'u': 'h', 'defaut': 8760},
            {'k': 'hours_noload', 'l': 'Heures sous tension par an', 'u': 'h', 'defaut': 8760},
            {'k': 'cost_active', 'l': "Coût de l'énergie active", 'u': 'devise/kWh', 'defaut': None},
            {'k': 'cost_reactive', 'l': "Coût de l'énergie réactive", 'u': 'devise/kVarh', 'defaut': None},
            {'k': 'n_installed', 'l': 'Transformateurs installés (vide = sans étude du nombre)', 'u': '-', 'defaut': None},
        ],
        'choix': [
            {'k': 'on_overload', 'l': 'Comportement en surcharge', 'options': ['warn', 'raise'], 'defaut': 'warn'},
        ],
        'resultats': [
            {'k': 'taux_charge', 'l': 'Taux de charge par transformateur', 'u': '%'},
            {'k': 'dP0_tot', 'l': 'Pertes actives à vide', 'u': 'kW'},
            {'k': 'dPch_tot', 'l': 'Pertes actives en charge', 'u': 'kW'},
            {'k': 'dQ0_tot', 'l': 'Pertes réactives à vide', 'u': 'kVar'},
            {'k': 'dQch_tot', 'l': 'Pertes réactives en charge', 'u': 'kVar'},
            {'k': 'dP_energy_active', 'l': "Pertes d'énergie active annuelles", 'u': 'kWh'},
            {'k': 'dQ_energy_reactive', 'l': "Pertes d'énergie réactive annuelles", 'u': 'kVarh'},
            {'k': 'Cet', 'l': 'Coût total des pertes', 'u': 'devise'},
            {'k': 'u_R', 'l': 'Chute ohmique à pleine charge', 'u': '%'},
            {'k': 'u_X', 'l': 'Chute inductive à pleine charge', 'u': '%'},
            {'k': 'S_max_efficiency', 'l': 'Charge de rendement maximal, par transformateur', 'u': 'kVA'},
            {'k': 'n_economic', 'l': 'Nombre économique en service', 'u': '-'},
            {'k': 'switching_loads', 'l': 'Charges de couplage (1 à 2, 2 à 3, ...)', 'u': 'kVA'},
            {'k': 'dP_energy_saving', 'l': "Énergie active gagnée au nombre économique", 'u': 'kWh'},
            {'k': 'cost_saving', 'l': 'Coût gagné au nombre économique', 'u': 'devise'},
            {'k': 'message', 'l': 'À retenir', 'u': ''},
        ],
    }

    def __init__(self, S_n, P0, Pcc, Ucc, I0,
                 S_ch=None, P_ch=None, cos_phi=None, n=1,
                 hours_load=HOURS_PER_YEAR, hours_noload=HOURS_PER_YEAR,
                 cost_active=None, cost_reactive=None, currency="",
                 U1n=None, U2n=None, f=None, name=None, on_overload="warn",
                 n_installed=None):
        # Caracteristiques plaque
        self.S_n = float(S_n)          # puissance apparente nominale (kVA)
        self.P0 = float(P0)            # pertes actives a vide (kW)
        self.Pcc = float(Pcc)          # pertes actives en charge a 75 C (kW)
        self.Ucc = float(Ucc)          # tension de court-circuit (%)
        self.I0 = float(I0)            # courant a vide (%)
        self.U1n = float(U1n) if U1n is not None else None
        self.U2n = float(U2n) if U2n is not None else None
        self.f = float(f) if f is not None else None
        self.name = name

        # Point de fonctionnement
        self.n = int(n)
        self.P_ch = float(P_ch) if P_ch is not None else None
        self.cos_phi = float(cos_phi) if cos_phi is not None else None
        # S_ch fournie directement, sinon deduite de P_ch / cos_phi
        if S_ch is not None:
            self.S_ch = float(S_ch)
        elif P_ch is not None and cos_phi is not None:
            self.S_ch = float(P_ch) / float(cos_phi)
        else:
            raise ValueError(
                "Fournir S_ch (kVA) ou bien P_ch (kW) ET cos_phi pour definir la charge"
            )

        self.hours_load = float(hours_load)
        self.hours_noload = float(hours_noload)
        self.cost_active = float(cost_active) if cost_active is not None else None
        self.cost_reactive = float(cost_reactive) if cost_reactive is not None else None
        self.currency = currency
        if on_overload not in ("warn", "raise"):
            raise ValueError(
                f"on_overload doit valoir 'warn' ou 'raise', recu {on_overload!r}")
        self.on_overload = on_overload
        if n_installed is not None and int(n_installed) != float(n_installed):
            raise ValueError(f"n_installed doit être un nombre entier, reçu {n_installed}")
        self.n_installed = int(n_installed) if n_installed is not None else None

        self._validate()

        # Resultats - pertes en puissance (instantanees)
        self.taux_charge = None        # taux de charge par Tr (%)
        self.surcharge = None          # True si taux_charge > 100 %
        self.dP0_tot = None            # pertes actives a vide (kW)
        self.dPch_tot = None           # pertes actives en charge (kW)
        self.dQ0_tot = None            # pertes reactives a vide (kVar)
        self.dQch_tot = None           # pertes reactives en charge (kVar)
        # Resultats - pertes en energie (annuelles)
        self.dP_energy_active = None   # pertes d'energie active (kWh)
        self.dQ_energy_reactive = None  # pertes d'energie reactive (kVarh)
        # Resultats - couts (dans la devise `currency`)
        self.Cea = None                # cout des pertes d'energie active
        self.Cer = None                # cout des pertes d'energie reactive
        self.Cet = None                # cout total des pertes
        # Résultats - plaque et nombre économique
        self.u_R = None                # chute ohmique à pleine charge (%)
        self.u_X = None                # chute inductive (%) ; None si la plaque est impossible
        self.S_max_efficiency = None   # charge de rendement maximal, par Tr (kVA)
        self.n_economic = None         # nombre économique en service
        self.switching_loads = None    # charges de couplage (kVA)
        self.dP_energy_saving = None   # énergie active gagnée (kWh/an) en passant de n à n_economic
        self.cost_saving = None        # coût gagné (devise/an)
        self.message = ""
        self.df = None

    def _validate(self):
        if self.S_n <= 0:
            raise ValueError(f"S_n doit etre > 0, recu {self.S_n}")
        if self.n < 1:
            raise ValueError(f"n doit etre >= 1, recu {self.n}")
        if self.S_ch < 0:
            raise ValueError(f"S_ch doit etre >= 0, recu {self.S_ch}")
        if self.cos_phi is not None and not 0 < self.cos_phi <= 1:
            raise ValueError(f"cos_phi doit etre dans ]0, 1], recu {self.cos_phi}")
        for label, val in (("P0", self.P0), ("Pcc", self.Pcc),
                           ("Ucc", self.Ucc), ("I0", self.I0)):
            if val < 0:
                raise ValueError(f"{label} doit etre >= 0, recu {val}")
        if self.n_installed is not None and self.n_installed < self.n:
            raise ValueError(f"n_installed = {self.n_installed} : au moins n = {self.n} transformateur(s) en service attendu(s)")

    def _controler_plaque(self):
        """u_R, u_X et charge de rendement maximal ; rend un message si la plaque est impossible."""
        self.u_R = 100.0 * self.Pcc / self.S_n
        self.S_max_efficiency = self.S_n * math.sqrt(self.P0 / self.Pcc) if self.Pcc > 0 else None
        if self.u_R <= self.Ucc * (1 + 1e-9):
            self.u_X = math.sqrt(max(self.Ucc ** 2 - self.u_R ** 2, 0.0))
            return None
        self.u_X = None
        return (f"Plaque impossible : 100 x Pcc / S_n = {self.u_R:.2f} % dépasse Ucc = {self.Ucc:g} %. "
                "Vérifier Pcc : les pertes en charge et leur coût sont sans doute surestimés.")

    def _pertes_annuelles(self, n):
        """(énergie active kWh/an, coût/an ou None) avec n transformateurs sous tension."""
        ratio = self.S_ch / self.S_n
        active = n * self.P0 * self.hours_noload + self.Pcc * ratio ** 2 / n * self.hours_load
        if self.cost_active is None:
            return active, None
        reactive = (n * self.I0 / 100.0 * self.S_n * self.hours_noload
                    + self.Ucc / 100.0 * self.S_ch ** 2 / self.S_n / n * self.hours_load)
        return active, active * self.cost_active + reactive * (self.cost_reactive or 0.0)

    def _nombre_economique(self):
        """Charges de couplage, nombre économique et gain ; rend les messages."""
        messages = []
        ca, cr = self.cost_active, self.cost_reactive or 0.0
        if ca is None:
            ca, cr = 1.0, 0.0
            if self.cost_reactive is not None:
                messages.append("Nombre économique sur l'énergie active seule : prix de l'énergie active manquant.")
        a0 = (self.P0 * ca + self.I0 / 100.0 * self.S_n * cr) * self.hours_noload
        ac = (self.Pcc * ca + self.Ucc / 100.0 * self.S_n * cr) * self.hours_load
        self.switching_loads = []
        impose = False
        for k in range(1, self.n_installed):
            seuil = self.S_n * math.sqrt(k * (k + 1) * a0 / ac) if ac > 0 else math.inf
            impose = impose or seuil > k * self.S_n
            self.switching_loads.append(round(min(seuil, k * self.S_n), 3))
        if impose:
            messages.append("Couplage à la puissance nominale, avant le seuil économique, là où celui-ci la dépasse.")
        possibles = [k for k in range(1, self.n_installed + 1) if self.S_ch <= k * self.S_n]
        if not possibles:
            possibles = [self.n_installed]
            messages.append("Charge supérieure à la puissance installée.")
        rang = 0 if self.cost_active is None else 1
        self.n_economic = min(possibles, key=lambda k: self._pertes_annuelles(k)[rang])
        avant, apres = self._pertes_annuelles(self.n), self._pertes_annuelles(self.n_economic)
        self.dP_energy_saving = avant[0] - apres[0]
        if self.cost_active is not None:
            self.cost_saving = avant[1] - apres[1]
        messages.insert(0, f"Nombre économique en service : {self.n_economic} sur {self.n_installed}.")
        return messages

    def calculate(self):
        """Execute le bilan complet et remplit self.df."""
        self.n_economic = self.switching_loads = self.dP_energy_saving = self.cost_saving = None
        n = self.n
        ratio = self.S_ch / self.S_n              # S_ch / S_n (charge totale)

        # Taux de charge par transformateur (charge repartie sur n Tr)
        self.taux_charge = (self.S_ch / (n * self.S_n)) * 100.0
        self.surcharge = self.taux_charge > 100.0
        if self.surcharge:
            message = (
                f"Transformateur {self.name or ''} en SURCHARGE : "
                f"{self.taux_charge:.1f} % de S_n = {self.S_n:g} kVA par Tr "
                f"(S_ch = {self.S_ch:g} kVA sur n = {n}). Les pertes cuivre sont "
                "extrapolees au carre hors du regime assigne ; la tenue thermique "
                "n'est pas evaluee."
            )
            if self.on_overload == "raise":
                raise ValueError(message)
            warnings.warn(message, TransformerOverloadWarning, stacklevel=2)

        plaque = self._controler_plaque()
        if plaque:
            warnings.warn(plaque, TransformerImpedanceWarning, stacklevel=2)
        self.message = " ".join(([plaque] if plaque else [])
                                + (self._nombre_economique() if self.n_installed is not None else []))

        # Pertes en puissance (kW / kVar)
        self.dP0_tot = n * self.P0                                  # actif a vide
        self.dPch_tot = (1.0 / n) * self.Pcc * ratio ** 2           # actif en charge
        self.dQ0_tot = n * (self.I0 / 100.0) * self.S_n             # reactif a vide
        self.dQch_tot = (1.0 / n) * (self.Ucc / 100.0) * (self.S_ch ** 2 / self.S_n)

        # Pertes en energie sur l'annee (kWh / kVarh)
        self.dP_energy_active = (self.dP0_tot * self.hours_noload
                                 + self.dPch_tot * self.hours_load)
        self.dQ_energy_reactive = (self.dQ0_tot * self.hours_noload
                                   + self.dQch_tot * self.hours_load)

        # Couts des pertes (optionnels, dans la devise `currency`)
        if self.cost_active is not None:
            self.Cea = self.dP_energy_active * self.cost_active
        if self.cost_reactive is not None:
            self.Cer = self.dQ_energy_reactive * self.cost_reactive
        if self.Cea is not None or self.Cer is not None:
            self.Cet = (self.Cea or 0.0) + (self.Cer or 0.0)

        self.df = pd.DataFrame([self.to_dict()])
        return self.df

    def to_dict(self):
        """Retourne le bilan sous forme de dictionnaire.

        Les colonnes de cout sont suffixees par la devise (`currency`) lorsqu'elle
        est renseignee, sinon par "cout" generique.
        """
        def r(x, nd=3):
            return round(x, nd) if x is not None else None

        cur = f"_{self.currency}" if self.currency else ""
        bilan = {
            "transformateur": self.name,
            "n_transformateurs": self.n,
            "S_n_kVA": self.S_n,
            "S_charge_kVA": r(self.S_ch),
            "taux_charge_%": r(self.taux_charge, 2),
            "surcharge": self.surcharge,
            "pertes_actives_vide_kW": r(self.dP0_tot),
            "pertes_actives_charge_kW": r(self.dPch_tot),
            "pertes_reactives_vide_kVar": r(self.dQ0_tot),
            "pertes_reactives_charge_kVar": r(self.dQch_tot),
            "energie_active_perdue_kWh": r(self.dP_energy_active, 1),
            "energie_reactive_perdue_kVarh": r(self.dQ_energy_reactive, 1),
            f"cout_pertes_actives{cur}": r(self.Cea, 2),
            f"cout_pertes_reactives{cur}": r(self.Cer, 2),
            f"cout_pertes_total{cur}": r(self.Cet, 2),
        }
        if self.n_installed is not None:        # colonnes de l'option seulement
            bilan.update({
                "n_installes": self.n_installed,
                "n_economique": self.n_economic,
                "charges_de_couplage_kVA": self.switching_loads,
                "energie_active_gagnee_kWh": r(self.dP_energy_saving, 1),
                f"cout_gagne{cur}": r(self.cost_saving, 2),
                "message": self.message,
            })
        return bilan

    def __repr__(self):
        if self.dP_energy_active is None:
            return (f"<TransformerEnergyBalance(S_n={self.S_n}kVA, "
                    f"S_ch={self.S_ch}kVA, n={self.n}) non calcule>")
        return (
            f"<TransformerEnergyBalance {self.name or ''} "
            f"n={self.n} S_n={self.S_n}kVA charge={self.taux_charge:.1f}% "
            f"dP={self.dP_energy_active:.0f}kWh dQ={self.dQ_energy_reactive:.0f}kVarh>"
        )


def balance_transformers(transformers):
    """Calcule le bilan pour une liste de transformateurs / modes de fonctionnement.

    Args:
        transformers (list[dict | TransformerEnergyBalance]): chaque dict accepte
            les memes arguments que TransformerEnergyBalance (S_n, P0, Pcc, Ucc,
            I0, S_ch ou P_ch+cos_phi, n, hours_load, hours_noload, couts, name).

    Returns:
        pandas.DataFrame: une ligne de bilan par entree.
    """
    rows = []
    for t in transformers:
        obj = t if isinstance(t, TransformerEnergyBalance) else TransformerEnergyBalance(**t)
        obj.calculate()
        rows.append(obj.to_dict())
    return pd.DataFrame(rows)
