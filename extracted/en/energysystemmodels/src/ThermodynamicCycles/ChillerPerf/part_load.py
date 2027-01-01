# -*- coding: utf-8 -*-
"""Performance d'un groupe froid à charge partielle : courbe PLR.

Le cycle ``Chiller`` calcule une thermodynamique parfaite : à débit réduit, son
EER reste **strictement constant**. Mesure du 2026-11-28 sur R-134a (5/40 degC,
eta_is 0,8) en réduisant le débit de frigorigène, seule façon d'exprimer la
charge : 5,350 à 100 %, 5,350 à 75 %, 5,350 à 50 %, 5,350 à 25 %. Un cycle mis
à l'échelle n'est pas un groupe à charge partielle.

Un groupe réel perd du COP à charge partielle pour quatre raisons distinctes,
que ce module traite séparément :

1. **le compresseur** perd du rendement isentropique sous la charge nominale ;
2. **les échangeurs** voient leur écart de température se creuser à débit
   réduit (le UA ne suit pas linéairement le débit) ;
3. **les auxiliaires** (pompes, ventilateurs, huile) comportent une part fixe
   qui ne suit pas la charge ;
4. **le tout-ou-rien** sous le seuil de modulation d'un compresseur.

**Ce que ce module ne fait PAS, et pourquoi** : il ne fournit **aucun
coefficient par défaut**. Les courbes PLR sont normalisées (AHRI 550/590,
EN 14511) et les coefficients d'un ajustement (Hydeman et al. 2002,
Braun-Klein-Mitchell) dépendent du type de compresseur et de la machine réelle.
Poser ici un jeu de constantes « typique » créerait une valeur par défaut sans
source — exactement ce que la bibliothèque s'interdit. L'appelant fournit soit
la courbe **mesurée** du constructeur (points PLR -> facteur), soit les
coefficients de son propre ajustement.

**Ce qui est vérifiable sans norme, et donc testé** : à PLR = 1 le facteur vaut
exactement 1 ; la courbe est monotone et positive ; l'énergie est conservée ;
un PLR nul rend une puissance nulle sans diverger ; les seuils sont respectés.

VALIDATION (test/ThermodynamicCycles/ChillerPerf/test_part_load_ashrae_se2024.py, 07/12/2026)
---------------------------------------------------------------------------------------------
ASHRAE Handbook HVAC Systems and Equipment 2024 (SI), ch. 43, Fig. 13
« Typical Screw Compressor Chiller Part-Load Power Consumption », p. 43.15
(`ashrae_hvac_systems_equipment_2024`) : courbe « 5 K reduction in entering
condenser water temperature » relevée sur l'image de la figure (analyse des
pixels, 26 abscisses de 8 à 88 % ; lecture à ~0,3 point). La même page donne
la modulation continue « down to 10 % or less ».
* ``CourbePLR`` construite sur 9 points (15, 25, ..., 85, 100 %), facteur =
  charge / puissance (0,628 à 15 %, 1,072 à 55 % : l'EER MONTE à charge
  partielle quand le condenseur se refroidit) ; ``GroupeFroidChargePartielle``
  rend aux 14 autres abscisses de [15 ; 88] % la puissance lue à **0,5 point**
  au plus (interpolation lineaire du facteur).
* Sous le premier point (12 %), l'extrapolation a plat donne 19,1 % pour
  22,4 % lus (-3,3 points) : c'est le cas que la classe signale par un
  avertissement (« hors de la plage mesuree »), ecart declare.
* Sous le seuil de 10 % (8 %), le groupe est a l'arret : la figure, elle,
  montre encore 20 % de puissance (modulation « 10 % or less ») -- le seuil
  est un parametre de commande, pas une donnee de la figure.
* Aucun calcul modifie. Les normes AHRI 550/590, EN 14511 et EN 14825 restent
  non detenues : pas d'IPLV / SEER confrontes.
* Scene PyqtSimulator « Groupe froid a charge partielle (ASHRAE 2024 ch. 43
  fig. 13) » (famille « 2 - Froid et cryogenie »), noeud 714.
"""

from __future__ import annotations

from dataclasses import dataclass, field

#: Seuil sous lequel un compresseur à une seule vis ne module plus : le groupe
#: fonctionne en tout-ou-rien. Valeur de **commande**, pas de physique : elle
#: est donc un paramètre, avec cette valeur par défaut seulement pour rendre le
#: cas le plus courant explicite.
PLR_COUPURE_DEFAUT = 0.25


@dataclass
class CourbePLR:
    """Performance à charge partielle, par interpolation d'une courbe mesurée.

    ``points`` est une suite de couples ``(PLR, facteur)`` **mesurés** (essai
    AHRI 550/590, EN 14511, ou relevé constructeur), le facteur étant le
    rapport ``EER(PLR) / EER_nominal``. L'interpolation est linéaire par
    morceaux entre les points, et **extrapolée à plat** hors des bornes : on ne
    devine pas au-delà de ce qui a été mesuré, on le signale.
    """

    points: list
    plr_coupure: float = PLR_COUPURE_DEFAUT

    _plr: list = field(default=None, repr=False)
    _fac: list = field(default=None, repr=False)

    def __post_init__(self):
        if not self.points or len(self.points) < 2:
            raise ValueError(
                "il faut au moins deux points (PLR, facteur) mesures : une "
                "courbe PLR ne se deduit pas, elle s'essaie (AHRI 550/590, "
                "EN 14511) ou vient du constructeur")
        paires = sorted((float(p), float(f)) for p, f in self.points)
        self._plr = [p for p, _ in paires]
        self._fac = [f for _, f in paires]
        if self._plr[0] < 0.0 or self._plr[-1] > 1.0:
            raise ValueError(
                "les PLR doivent etre dans [0 ; 1] (recu %.2f a %.2f)"
                % (self._plr[0], self._plr[-1]))
        if any(f <= 0.0 for f in self._fac):
            raise ValueError("un facteur de performance nul ou negatif n'a pas de sens")
        if not 0.0 <= self.plr_coupure < 1.0:
            raise ValueError(
                "plr_coupure doit etre dans [0 ; 1[ (recu %r)" % self.plr_coupure)

    # ------------------------------------------------------------------ #
    def facteur(self, plr):
        """Facteur multiplicatif de l'EER au taux de charge ``plr``."""
        if plr < 0.0:
            raise ValueError("PLR negatif (%r)" % plr)
        if plr > 1.0:
            raise ValueError(
                "PLR = %r > 1 : un groupe ne peut pas depasser sa charge "
                "nominale sans surcharge, cas non couvert" % plr)
        if plr <= self.plr_coupure:
            return 0.0
        # interpolation lineaire par morceaux, extrapolation a plat aux bornes
        if plr <= self._plr[0]:
            return self._fac[0]
        if plr >= self._plr[-1]:
            return self._fac[-1]
        for k in range(1, len(self._plr)):
            if plr <= self._plr[k]:
                p0, p1 = self._plr[k - 1], self._plr[k]
                f0, f1 = self._fac[k - 1], self._fac[k]
                t = (plr - p0) / (p1 - p0)
                return f0 + t * (f1 - f0)
        return self._fac[-1]

    def hors_domaine(self, plr):
        """Vrai si le PLR sort de la plage effectivement mesurée."""
        return self.plr_coupure < plr < self._plr[0] or plr > self._plr[-1]

    @property
    def points_mesures(self):
        """Bornes de la plage réellement mesurée, ``(PLR_min, PLR_max)``."""
        return (self._plr[0], self._plr[-1])


@dataclass
class GroupeFroidChargePartielle:
    """Groupe froid réel : puissance appelée et électricité, à charge donnée.

    Le cycle thermodynamique (``ThermodynamicCycles.Chiller``) donne la
    performance **au point nominal**. Ce modèle la corrige de la charge, des
    auxiliaires et de la modulation.

    Paramètres
    ----------
    eer_nominal : EER du cycle au point nominal (sortie de ``Chiller.EER``).
    courbe : ``CourbePLR`` de la machine (mesures constructeur ou AHRI/EN).
    puissance_aux_fixe_kW : auxiliaires qui tournent dès que le groupe est en
        marche (pompes d'huile, ventilateurs de condenseur à débit minimal).
    puissance_aux_variable_kW : auxiliaires proportionnels à la charge
        (ventilateurs à variation de vitesse, pompes secondaires).
    """

    eer_nominal: float
    courbe: CourbePLR
    puissance_aux_fixe_kW: float = 0.0
    puissance_aux_variable_kW: float = 0.0

    def __post_init__(self):
        if self.eer_nominal <= 0.0:
            raise ValueError(
                "l'EER nominal doit etre > 0 (recu %r) : il vient du cycle "
                "thermodynamique, pas d'une valeur par defaut"
                % (self.eer_nominal,))
        if self.puissance_aux_fixe_kW < 0.0 or self.puissance_aux_variable_kW < 0.0:
            raise ValueError("les puissances d'auxiliaires ne peuvent pas etre negatives")

    # ------------------------------------------------------------------ #
    def calculer(self, demande_froid_kW, capacite_nominale_kW):
        """État du groupe pour une demande de froid donnée.

        Rend un dict : ``plr``, ``marche``, ``q_froid_kW``, ``w_comp_kW``,
        ``w_aux_kW``, ``w_total_kW``, ``eer_reel``, ``avertissements``,
        ``non_couvert_kW`` (demande que le groupe ne fournit pas : excédent sur
        la capacité, ou toute la demande sous le seuil de coupure).

        Corrigé le 23/12/2026 (VB32) : au-delà de la capacité, le froid rendu et
        la puissance du compresseur étaient calculés sur la demande (1 300 kW
        rendus par un groupe de 1 000 kW) ; ils le sont sur la capacité.
        """
        if capacite_nominale_kW <= 0.0:
            raise ValueError("capacite nominale nulle ou negative")
        if demande_froid_kW < 0.0:
            raise ValueError(
                "demande de froid negative (%r) : une machine ne produit pas "
                "de chaleur par ce modele" % demande_froid_kW)

        avertissements = []
        plr = demande_froid_kW / capacite_nominale_kW
        if plr > 1.0:
            avertissements.append(
                "PLR = %.3f > 1 : la demande depasse la capacite, le groupe ne "
                "peut la fournir seul (appoint ou seconde machine requis)" % plr)
            plr = 1.0
        q_froid = min(demande_froid_kW, capacite_nominale_kW)

        marche = plr > self.courbe.plr_coupure
        if not marche:
            if demande_froid_kW > 0.0:
                avertissements.append(
                    "PLR = %.3f sous le seuil de coupure %.2f : groupe a l'arret, "
                    "la demande n'est pas couverte" % (plr, self.courbe.plr_coupure))
            return {
                'plr': plr, 'marche': False, 'q_froid_kW': 0.0,
                'w_comp_kW': 0.0, 'w_aux_kW': 0.0, 'w_total_kW': 0.0,
                'eer_reel': 0.0, 'non_couvert_kW': demande_froid_kW,
                'avertissements': avertissements,
            }

        if self.courbe.hors_domaine(plr):
            avertissements.append(
                "PLR = %.3f hors de la plage mesuree [%.2f ; %.2f] : facteur "
                "extrapole a plat"
                % (plr, self.courbe.points_mesures[0],
                   self.courbe.points_mesures[-1]))

        facteur = self.courbe.facteur(plr)
        eer_reel = self.eer_nominal * facteur
        w_comp = q_froid / eer_reel
        w_aux = (self.puissance_aux_fixe_kW
                 + self.puissance_aux_variable_kW * plr)
        w_total = w_comp + w_aux
        return {
            'plr': plr, 'marche': True, 'q_froid_kW': q_froid,
            'w_comp_kW': w_comp, 'w_aux_kW': w_aux, 'w_total_kW': w_total,
            'eer_reel': eer_reel, 'facteur': facteur,
            'non_couvert_kW': demande_froid_kW - q_froid,
            'avertissements': avertissements,
        }

