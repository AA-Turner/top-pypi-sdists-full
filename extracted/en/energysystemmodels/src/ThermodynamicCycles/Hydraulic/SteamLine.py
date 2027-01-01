# -*- coding: utf-8 -*-
"""Ligne de vapeur calorifugée : perte de charge, déperditions le long de la
ligne et condensat soutiré aux purgeurs.

FUSIONNÉ DANS ``StraightPipe`` (02/12/2026, demande de Zoheir) : le calcul vit
dans ``StraightPipe.Object`` (option ``heat_loss=True``, désactivée par
défaut, sans effet sur le calcul historique). ``SteamLine.Object`` n'est plus
qu'un ``StraightPipe`` préréglé (``heat_loss=True``, ports sans rappel de
propagation, rugosité de l'acier du commerce) qui garde ses noms d'attributs
(``d_i`` = ``d_hyd``, ``roughness`` = ``K``) : scripts, nœud 707 et scènes
inchangés.

    Inlet (vapeur) --> |=========== ligne L ===========| --> Outlet (vapeur)
                                      |
                                      v Condensate_Outlet (purgeurs)

RÉUTILISE, sans les dupliquer :
* ``Hydraulic.StraightPipe`` : perte de charge de la ligne (gaz réel par
  tronçons, CoolProp ; validé sur Crane TP-410 Ex. 7-10) ;
* ``HeatTransfer.ThermalNetwork`` : déperdition d'un segment par la chaîne
  film intérieur -> tube -> isolant -> surface extérieure, côté extérieur
  coefficient combiné imposé (``h_out``) OU convection naturelle sur cylindre
  horizontal (Churchill & Chu, Çengel éq. 9-25) + rayonnement ;
* ``ThermoPropsSI`` (CoolProp) : états (P, h) le long de la ligne.

MARCHE PAR SEGMENTS (``n_segments``) : la pression varie linéairement de
l'entrée à la sortie (ΔP de ``StraightPipe``) ; dans chaque segment, la
déperdition est calculée à la température du fluide (P, h) locale puis
retranchée à l'enthalpie. Dès que l'enthalpie passe sous celle de la vapeur
saturée, l'excédent est CONDENSÉ et soutiré (``drain=True``, purgeurs) :
m_cond = Σ (h_g − h) m / (h_g − h_l) par segment, la vapeur repart saturée ;
``drain=False`` : le condensat reste entraîné (vapeur humide en sortie).

HYPOTHÈSES DÉCLARÉES
--------------------
* Film intérieur : ``h_in`` imposé ; None = résistance négligée (vapeur qui
  condense, h ~ 10⁴ W/m²K). La convection forcée en vapeur surchauffée n'est
  pas calculée ici.
* Régime permanent ; ligne horizontale ; ΔP calculé sans la déperdition
  (couplage faible : le débit de condensat est de l'ordre du % du débit).
* Condensat soutiré au titre de liquide saturé à la pression locale.
* Vapeur sèche saturée à l'entrée : ΔP calculé en gaz (h_g + 1 J/kg), la
  frontière titre = 1 étant lue diphasique par ``StraightPipe``.

VALIDATION (test/Hydraulic/test_ligne_vapeur.py, 2026-12-02)
----------------------------------------------------------
* Çengel & Ghajar, *Heat and Mass Transfer* 5e éd. SI (2015), Example 3-8
  « Heat Loss through an Insulated Steam Pipe », p. 166-167 : vapeur à
  320 °C, fonte Ø 5/5,5 cm (k 80), laine de verre 3 cm (k 0,05), h1 60,
  h2 combiné 18 W/m²K, ambiance 5 °C : 121 W par mètre publiés (R_total
  2,61 K/W) -- retrouvé à l'arrondi de la source près ; ΔT isolant 284 °C.
* Bilan : Q_perdu = m h_e − m_vap h_s − m_cond h_cond, fermé à 1e-9 ;
  vapeur saturée sans perte de charge : m_cond = Q / h_fg (1e-9). Avec la
  perte de charge, la vapeur détendue se surchauffe légèrement et une part
  de Q consomme cette surchauffe : condensat < Q / h_fg (mesuré : DN80,
  10 bar, 100 m, 50 mm d'isolant : 53 W/m, 8,6 kg/h contre 9,5).
* Mode ``pressure_drop_mode='segmented'`` (lot V4) : ΔP de chaque segment à
  son état local. Un segment donne exactement le mode global (1e-12) ; à 20
  segments, la vapeur qui se détend accélère et ΔP croît de 0,7 % (DN80,
  10 bar, 100 m, sèche ou surchauffée 250 °C) ; 40 segments : < 0,05 % de
  plus. Condensat entraîné (``drain=False``) : vapeur humide -> Lockhart-
  Martinelli (validé Perry éq. 6-134 dans StraightPipe) ; une phase liquide
  LAMINAIRE (vapeur peu chargée, Re_L ~ 200) est REFUSÉE avec son motif ;
  ``two_phase_policy='homogeneous'`` (hypothèse déclarée) calcule alors un ΔP
  plus FAIBLE que la vapeur sèche (mélange plus dense, plus lent : limite
  connue du modèle homogène, aucune source chiffrée détenue pour la trancher).
* Convection naturelle extérieure de ``PipeInsulationAnalysis`` : propriétés
  de l'air à la température de film depuis le 23/12/2026 (Çengel Ex. 9-1 :
  +1,7 %). Avant, à T_amb, h était sous-estimé sur une conduite NUE chaude
  (−15 % vers 200 °C de surface) ; calorifugée, sans effet notable.
"""
from __future__ import annotations

from ThermodynamicCycles.Hydraulic import StraightPipe as _SP
from ThermodynamicCycles.Hydraulic.StraightPipe import (   # noqa: F401 (API)
    HeatLossLineError, line_pressure_drop)

#: nom historique de l'exception (même classe)
SteamLineError = HeatLossLineError


class Object(_SP.Object):
    """``StraightPipe`` préréglé en ligne à déperditions (voir le module)."""

    def __init__(self):
        super().__init__()
        self.Inlet.callback = None       # comportement historique : ports simples
        self.Outlet.callback = None
        self.heat_loss = True
        self.d_hyd = None                # à spécifier (d_i)
        self.L = None
        self.K = 0.046e-3                # m, acier du commerce
        # HISTORIQUE (compatibilite nœud 707 et scenes) : soutirage le long
        # de la ligne vers un 3e port. Le modele recommande est StraightPipe
        # (heat_loss=True, condensat entraine) suivi d'un purgeur en ligne.
        from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
        self.Condensate_Outlet = FluidPort()
        self.drain = True

    @property
    def d_i(self):
        return self.d_hyd

    @d_i.setter
    def d_i(self, value):
        self.d_hyd = value

    @property
    def roughness(self):
        """Rugosité absolue (m) = ``StraightPipe.K``."""
        return self.K

    @roughness.setter
    def roughness(self, value):
        # StraightPipe.__init__ pose le DRAPEAU booléen « rugosité prise en
        # compte » sous ce nom : il est conservé à part.
        if isinstance(value, bool):
            self._roughness_flag = value
        else:
            self.K = value


SteamLine = Object
