# -*- coding: utf-8 -*-
"""Refroidisseur évaporatif, direct ou indirect (2026-11-09).

Source : ASHRAE Handbook -- HVAC Systems and Equipment 2008 (SI), ch.40
« Evaporative Air-Cooling Equipment » :

* **direct** (p.40.1, éq. 1) : efficacité de saturation
  ``εe = (t1 - t2) / (t1 - t1*)``, avec t1* la température thermodynamique
  de bulbe humide de l'air ENTRANT. Le procédé est adiabatique : l'air suit
  la ligne de t* constant. L'état de sortie est donc (t2, t1*), dont
  l'humidité vient de l'éq. (33) d'ASHRAE Fundamentals 2021 ch.1 (forme
  fermée de l'éq. 31, `air_humide.Air_w(T_db, T_wb)`) ;
* **indirect** (p.40.3, éq. 2) : « wet-bulb depression efficiency »
  ``WBDE = (t1 - t2) / (t1 - ts')``, avec ts' la température humide de l'air
  SECONDAIRE entrant. L'air primaire est refroidi SENSIBLEMENT : son humidité
  absolue ne change pas.

Ce que le modèle NE fait PAS (écarts déclarés, invariant n.4) :

* l'efficacité est une DONNÉE (catalogue constructeur) : ASHRAE en donne la
  plage, 70 à plus de 95 % en direct selon l'épaisseur du média et la vitesse
  (p.40.2), 60 à 80 % en indirect (p.40.3) -- pas de valeur par défaut ;
* en indirect, le côté secondaire (débit, eau évaporée, état de rejet) n'est
  pas calculé : seule sa température humide d'entrée intervient ;
* la perte de charge est imposée (``P_drop``, Pa), pas corrélée : ASHRAE ne
  donne que des plages (60 à 185 Pa côté soufflage en indirect, p.40.3).
"""

from AHU.air_humide import air_humide
from AHU.AirPort.AirPort import AirPort
from ThermodynamicCycles.results_frame import build_df

KINDS = ("direct", "indirect")


def source_citation():
    """Citation des équations employées (import paresseux du registre)."""
    from ThermodynamicCycles.References import cite
    return (
        cite('ashrae_hvac_systems_equipment_2008', chapter=40, page='40.1',
             note="éq. (1), efficacité de saturation du refroidisseur direct"),
        cite('ashrae_hvac_systems_equipment_2008', chapter=40, page='40.3',
             note="éq. (2), wet-bulb depression efficiency de l'indirect"),
    )


class Object:
    """Refroidisseur évaporatif. Paramètres :

    * ``kind`` : ``"direct"`` ou ``"indirect"`` ;
    * ``effectiveness`` : εe (direct) ou WBDE (indirect), fraction dans ]0, 1] ;
    * ``secondary_wet_bulb_degC`` (indirect) : t* de l'air secondaire entrant,
      ou à défaut l'état de ``Secondary_Inlet`` (``AirPort``) ;
    * ``P_drop`` : perte de charge côté air traité, Pa (0 = non modélisée).

    VALIDATION
    * direct (test/Reference/test_vb176_traitement_air_trott.py, 25/12/2026, VB176) : A. R. Trott et
      T. Welch, Refrigeration and Air-Conditioning, 3e éd., Butterworth-Heinemann, 2000, Example 25.1
      p. 258 (``trott_welch_2000``), air à 37 °C et 24 % de saturation (degré de saturation, p. 229),
      efficacité 75 % : enthalpie d'entrée 62,57 kJ/kg pour 62,67, température humide 21,63 °C pour 21,5
      (lue sur le diagramme), sortie 25,47 °C pour 25,4, eau évaporée 0,407e-3 kg/(s kW) pour 0,4e-3.
      Tolérances : 0,2 K sur la température humide, 0,1 K sur la sortie, 3 % sur l'eau.
    * indirect (test/ThermodynamicCycles/test_evaporative_cooler.py) : ASHRAE Handbook - HVAC Systems and
      Equipment 2008, ch. 40, exemple de la Fig. 5 p. 40.3-40.4 : 15,85 °C humide en sortie pour 15,8.
    """

    #: Contrat d'interface (lu par l'audit de parité des nœuds) : `id` n'est
    #: qu'une étiquette d'affichage du `df`, pas un paramètre de calcul.
    CONFIGURABLE_INPUTS = ("kind", "effectiveness", "secondary_wet_bulb_degC", "P_drop")

    INTERFACE = {'titre': 'Refroidisseur évaporatif direct ou indirect', 'entrees': ['Inlet', 'Secondary_Inlet'], 'sorties': ['Outlet'], 'parametres': [{'k': 'effectiveness', 'l': 'Efficacité (direct) ou WBDE (indirect)', 'u': '', 'defaut': 0.8}, {'k': 'secondary_wet_bulb_degC', 'l': "Température humide de l'air secondaire (indirect)", 'u': '°C', 'defaut': None}, {'k': 'P_drop', 'l': 'Perte de charge', 'u': 'Pa', 'defaut': 0.0}], 'choix': [{'k': 'kind', 'l': 'Type', 'options': ['direct', 'indirect'], 'defaut': 'direct'}], 'resultats': [{'k': 'T_out', 'l': 'Température de sortie', 'u': '°C'}, {'k': 'T_wb_out', 'l': 'Température humide de sortie', 'u': '°C'}, {'k': 'F_water', 'l': 'Eau évaporée', 'u': 'kg/s'}, {'k': 'Q_sensible', 'l': 'Puissance sensible (négatif = refroidissement)', 'u': 'W'}]}

    def __init__(self):
        self.Inlet = AirPort()
        self.Outlet = AirPort()
        self.Secondary_Inlet = AirPort()
        self.kind = "direct"
        self.effectiveness = None
        self.secondary_wet_bulb_degC = None
        self.P_drop = 0.0
        self.id = None
        self.Timestamp = None    # impose par l'appelant, sinon date du calcul
        # résultats
        self.T_in = self.T_out = self.T_wb_in = self.T_wb_out = None
        self.F_dry = None
        self.F_water = 0.0       # eau évaporée dans l'air traité, kg/s
        self.Q_sensible = None   # W, négatif = refroidissement
        self.df = None

    # ------------------------------------------------------------------
    def _check(self):
        if self.kind not in KINDS:
            raise ValueError("EvaporativeCooler : kind %r inconnu, attendu %s"
                             % (self.kind, KINDS))
        eps = self.effectiveness
        if eps is None:
            raise ValueError(
                "EvaporativeCooler : efficacité à renseigner (donnée "
                "constructeur ; ASHRAE HVAC S&E 2008 ch.40 n'en donne que la "
                "plage : 70 à 95 %% en direct, 60 à 80 %% en indirect)")
        if not 0.0 < eps <= 1.0:
            raise ValueError("EvaporativeCooler : efficacité %r hors de ]0, 1] "
                             "(fraction, pas pourcentage)" % (eps,))
        for name in ("F", "h", "w"):
            if getattr(self.Inlet, name) is None:
                raise ValueError("EvaporativeCooler : Inlet.%s non renseigné" % name)

    def _secondary_wet_bulb(self):
        if self.secondary_wet_bulb_degC is not None:
            return float(self.secondary_wet_bulb_degC)
        s = self.Secondary_Inlet
        if s.h is None or s.w is None:
            raise ValueError(
                "EvaporativeCooler indirect : température humide de l'air "
                "secondaire à renseigner (secondary_wet_bulb_degC ou "
                "Secondary_Inlet.h / .w)")
        return air_humide.Air_T_wb(T_db=s.T, w=s.w, P=s.P)

    # ------------------------------------------------------------------
    def calculate(self):
        self._check()
        P = self.Inlet.P
        w1 = self.Inlet.w
        t1 = air_humide.Air_T_db(h=self.Inlet.h, w=w1)
        self.T_in = t1
        self.T_wb_in = air_humide.Air_T_wb(T_db=t1, w=w1, P=P)
        eps = float(self.effectiveness)

        if self.kind == "direct":
            t_star = self.T_wb_in
            t2 = t1 - eps * (t1 - t_star)                         # éq. (1)
            w2 = air_humide.Air_w(T_db=t2, T_wb=t_star, P=P)      # t* constant
            w2 = max(w2, w1)          # arrondi de w à 1e-3 g/kg : jamais de condensation
        else:
            t_sec = self._secondary_wet_bulb()
            if t_sec >= t1:
                raise ValueError(
                    "EvaporativeCooler indirect : t* secondaire %.2f °C >= t "
                    "primaire %.2f °C, aucun refroidissement possible" % (t_sec, t1))
            t2 = t1 - eps * (t1 - t_sec)                          # éq. (2)
            w2 = w1                                               # sensible seul
            dew = air_humide.Air_T_dp(w=w1, P=P)
            if t2 < dew:
                raise ValueError(
                    "EvaporativeCooler indirect : sortie %.2f °C sous le point "
                    "de rosée %.2f °C de l'air primaire ; la condensation n'est "
                    "pas modélisée" % (t2, dew))

        h2 = air_humide.Air_h(T_db=t2, w=w2)
        self.T_out = t2
        self.T_wb_out = air_humide.Air_T_wb(T_db=t2, w=w2, P=P)
        self.F_dry = self.Inlet.F / (1.0 + w1 / 1000.0)
        self.F_water = self.F_dry * (w2 - w1) / 1000.0
        # Q sensible : cp de l'air humide, éq. (30) d'ASHRAE Fund. 2021 ch.1
        self.Q_sensible = self.F_dry * (1.006 + 1.86 * w1 / 1000.0) * (t2 - t1) * 1000.0

        self.Outlet.w = w2
        self.Outlet.h = h2
        self.Outlet.P = P - float(self.P_drop)
        self.Outlet.F_dry = self.F_dry
        self.Outlet.F = self.F_dry * (1.0 + w2 / 1000.0)
        self.Outlet.update_properties()

        self.df = build_df(self, {
            'ID': self.id, 'kind': self.kind, 'effectiveness': eps,
            'T_in (C)': round(t1, 2), 'T_wb_in (C)': round(self.T_wb_in, 2),
            'T_out (C)': round(t2, 2), 'T_wb_out (C)': round(self.T_wb_out, 2),
            'Outlet.RH (%)': round(self.Outlet.RH, 1),
            'Outlet.w (g/kg)': round(w2, 3), 'Outlet.F (kg/s)': round(self.Outlet.F, 4),
            'F_water (kg/s)': round(self.F_water, 6),
            'Q_sensible (kW)': round(self.Q_sensible / 1000.0, 3),
            'Outlet.P (Pa)': round(self.Outlet.P, 1)})
        return self
