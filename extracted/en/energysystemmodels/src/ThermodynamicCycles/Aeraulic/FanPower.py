"""Ventilateur de CTA : puissance electrique, SFP et energie annuelle.

Ce module ne trace pas de courbe de ventilateur : il repond a la question du
diagnostic energetique — **combien d'electricite coute la perte de charge d'un
reseau**, et donc combien rapporte le fait de la reduire.

Loi de puissance
----------------
    P_electrique[W] = Qv[m3/s] * dP_total[Pa] / (eta_ventilateur * eta_transmission)

``dP_total`` est la pression TOTALE du reseau (filtres, batteries, gaines,
registres, bouches), pas la seule perte du composant etudie. C'est l'erreur qui
fait conclure a tort qu'un filtre plus fin coute plus qu'il ne rapporte : la
sensibilite vaut ``Qv / eta`` par pascal de filtre, et le rapport au calcul
naif est ``dP_total / dP_filtre`` (handbook, ch.6 : 800/100 = 8).

SFP (puissance specifique des ventilateurs)
-------------------------------------------
    SFP[W/(m3/s)] = P_electrique / Qv

C'est la grandeur des cahiers des charges de CTA (EN 13053, EN 16798-3) : elle
separe le choix du ventilateur de la taille de l'installation. Elle est
publiee, jamais imposee — aucune classe SFP n'est codee en dur.

Energie annuelle
----------------
    E[kWh/an] = P_electrique[kW] * heures_par_an

Deux variantes utiles au livre :

* ``energy_kWh(heures_par_an)`` : fonctionnement continu a debit constant
  (le cas d'une CTA de salle propre, 8 760 h) ;
* ``energy_kWh_variateur(charge_moyenne)`` : debit reduit a charge partielle,
  ou la puissance suit la loi cubique du ventilateur (``P ~ N^3``) si le
  debit est tenu par variation de vitesse — **hypothese declaree**, elle ne
  vaut pas pour un registre d'equilibrage.

Ce que le modele ne fait pas
----------------------------
* pas de courbe caracteristique, donc pas de point de fonctionnement : la
  pression totale est une ENTREE (mesuree ou dimensionnee) ;
* pas de rendement de ventilateur par technologie : il se saisit (0,45 pour un
  ventilateur a courroie ancien, 0,60 a 0,70 pour un entrainement direct a
  moteur EC) ;
* pas de classe SFP passeport : aucune source detenue ne les chiffre ici.

Recalcul (VB79, 23/12/2026)
---------------------------
Les methodes d'energie et ``cout_annuel`` relisent TOUJOURS les reglages :
changer ``delta_P_total`` puis demander le cout rend le cout du nouveau
reglage. ``cout_annuel`` garde le dernier mode d'energie demande (debit
constant, ou variateur a la charge donnee) et ses heures ; ``calculate()`` et
``energy_kWh()`` reviennent au debit constant. Un refus vide les resultats.
``df`` reste le tableau du dernier ``calculate()``.

VALIDATION (test/ThermodynamicCycles/Aeraulic/test_fan_power_merigoux_1999.py, 07/12/2026)
------------------------------------------------------------------------------------------
* Merigoux, *Ventilateurs. Compresseurs -- Notions fondamentales*, Techniques
  de l'Ingenieur BM 4 500 (1999), § 3.4 « Exemple general » p. 28-29
  (`merigoux_1999_bm4500`), ventilation d'un banc d'essai moteur :
  q_m = 2,986 kg/s, rho = 1,128 kg/m3 -> q_v = 2,647 m3/s (p. 28), retrouve a
  1e-3 par le port amont ; point M de la Fig. 39 : 2,78 m3/s, 800 Pa (320 + 480,
  p. 28), rendement 0,73, puissance « 3 kW » LUE sur la figure (p. 29) ->
  3 046,6 W calcules, **+1,6 %** (lecture graphique, ecart declare) ;
  transmission : « ajouter environ 5 % », 3,15 kW publies -> 3 198,9 W avec
  eta_transmission = 1/1,05, +1,6 % (le livre ajoute 5 % a la valeur lue).
  SFP = 1 095,9 W/(m3/s) (= dP / eta / eta_t, sans valeur publiee).
* Simpson & Marchi 2013, J. Hydraul. Eng. (`simpson_marchi_2013`), lois de
  similitude eq. (3c) p. 4 : P2/P1 = (N2/N1)^3 a rendement constant --
  ``energy_kWh_variateur`` la suit a 1e-12. **Limite declaree** (p. 5, Table 1) :
  le rendement baisse avec la vitesse ; 83,6 -> 83,5 % pour une grosse machine
  (ecart 0,1 %), 56 % predit contre 52 % mesure pour une petite pompe de 5,5 kW :
  la loi cubique sous-estime alors l'energie de 56/52 - 1 = 7,7 %. Non corrige
  (rendement saisi constant) ; Sherman & Wray 2010 (courbes de reseau) et
  Gan & Riffat 2000 (pertes de jonction) ne donnent pas de cas applicable a
  cette classe.
* Desai 2015, Example 9.1 p. 200 du PDF (test/Reference/test_vb164_desai_electricite.py) :
  ventilateur de 50 hp a 100, 80 et 60 % de vitesse, 139 875 / 143 232 / 30 213
  roupies par an, retrouves a 1 roupie pres (``energy_kWh_variateur``).
* Scene PyqtSimulator « Ventilateur puissance SFP (Merigoux 1999 BM 4500) »
  (famille « 4 - Composants et utilites »), noeud 713.
* L. Jayamaha, *Energy-Efficient Building Systems* (McGraw-Hill, 2007), ch. 6
  (``jayamaha_2007``), test/Reference/test_vb179_filtre_serpentin_jayamaha.py
  (25/12/2026, VB179) : Example 6.3 p. 165 (éq. 6.4), 10 m3/s, 168 Pa, rendement
  0,70 -> 2,400 kW pour 2,4 ; Example 6.2 p. 163, 10 m3/s sous 500 puis 450 Pa au
  rendement 0,50 de l'énoncé -> 10,0 puis 9,0 kW. ERREUR DE L'OUVRAGE : il imprime
  8,5 kW par P2 = P1 (p2/p1)^1,5, valeur que la classe ne rend qu'au débit réduit de
  9,49 m3/s (lois de similitude) ; au débit de conception, l'économie est de 1,0 kW
  et non de 1,5 kW.
"""

import math

import pandas as pd

from ThermodynamicCycles.References import cite


class FanPower:
    """Ventilateur de CTA : P = Qv dP / (eta_v eta_t), SFP et energie annuelle.

    Le debit peut etre donne directement (``qv_m3_s``) ou deduit d'un port
    amont (``Inlet``) comme le font les composants aerauliques.
    """

    INTERFACE = {
        'titre': 'Puissance électrique de ventilateur',
        'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'qv_m3_s', 'l': 'Débit volumique', 'u': 'm3/s', 'defaut': 2.78},
            {'k': 'rho', 'l': "Masse volumique de l'air", 'u': 'kg/m3', 'defaut': 1.2},
            {'k': 'delta_P_total', 'l': 'Pression totale du réseau', 'u': 'Pa', 'defaut': 800.0},
            {'k': 'eta_fan', 'l': 'Rendement du ventilateur', 'u': '-', 'defaut': 0.6},
            {'k': 'eta_transmission', 'l': 'Rendement de la transmission', 'u': '-', 'defaut': 1.0},
            {'k': 'eta_motor', 'l': 'Rendement du moteur', 'u': '-', 'defaut': 1.0},
            {'k': 'hours_per_year', 'l': 'Heures de fonctionnement par an', 'u': 'h', 'defaut': 8760.0},
        ],
        'choix': [],
        'resultats': [
            {'k': 'Qv_m3_s', 'l': 'Débit volumique retenu', 'u': 'm3/s'},
            {'k': 'P_shaft_W', 'l': "Puissance à l'arbre", 'u': 'W'},
            {'k': 'P_electric_W', 'l': 'Puissance électrique', 'u': 'W'},
            {'k': 'SFP_W_per_m3s', 'l': 'Puissance spécifique SFP', 'u': 'W/(m3/s)'},
            {'k': 'energy_kWh_year', 'l': 'Consommation annuelle', 'u': 'kWh/an'},
        ],
    }

    def __init__(self):
        self.Timestamp = None
        self.df = []

        #: Debit volumique (m3/s). Ignore si ``Inlet.F`` et rho sont fournis.
        self.qv_m3_s = None
        #: Masse volumique de l'air (kg/m3), lue sur le port si None.
        self.rho = 1.2
        #: Pression TOTALE du reseau (Pa), filtres et reseau compris.
        self.delta_P_total = 800.0
        #: Rendement du ventilateur (0-1).
        self.eta_fan = 0.60
        #: Rendement de la transmission (courroie 0,90 ; direct 1,00).
        self.eta_transmission = 1.00
        #: Rendement du moteur (0-1), applique apres la transmission.
        self.eta_motor = 1.00
        #: Heures de fonctionnement par an.
        self.hours_per_year = 8760.0

        # --- resultats ---
        self.Qv_m3_s = None
        self.P_shaft_W = None
        self.P_electric_W = None
        self.SFP_W_per_m3s = None
        self.energy_kWh_year = None
        self.citations = []
        # dernier mode d'energie demande, relu par cout_annuel
        self._charge = None             # None = debit constant
        self._heures_imposees = None    # argument hours_per_year, sinon None
        self._heures_attribut = None    # self.hours_per_year a ce moment-la

    # ------------------------------------------------------------------ entrees
    def _resolve_flow(self):
        """Debit volumique : la valeur saisie, sinon le port amont."""
        if self.qv_m3_s is not None:
            if self.qv_m3_s <= 0:
                raise ValueError('qv_m3_s doit etre > 0')
            return float(self.qv_m3_s)
        port = getattr(self, 'Inlet', None)
        if port is not None and getattr(port, 'F', None):
            if self.rho is None or self.rho <= 0:
                raise ValueError('rho doit etre > 0 pour deduire Qv du debit massique')
            return float(port.F) / float(self.rho)
        raise ValueError(
            'debit requis : renseigner qv_m3_s, ou Inlet.F avec rho')

    def puissance_electrique(self):
        """Puissance electrique absorbee, en W (et la puissance a l'arbre)."""
        self.Qv_m3_s = self.P_shaft_W = self.P_electric_W = None
        self.SFP_W_per_m3s = self.energy_kWh_year = None
        qv = self._resolve_flow()
        if self.delta_P_total is None or self.delta_P_total <= 0:
            raise ValueError('delta_P_total doit etre > 0 (Pa, pression TOTALE)')
        for nom in ('eta_fan', 'eta_transmission', 'eta_motor'):
            valeur = getattr(self, nom)
            if valeur is None or not 0.0 < valeur <= 1.0:
                raise ValueError('%s doit etre dans ]0 ; 1]' % nom)

        self.Qv_m3_s = qv
        self.P_shaft_W = qv * float(self.delta_P_total) / float(self.eta_fan)
        self.P_electric_W = (self.P_shaft_W
                             / (float(self.eta_transmission) * float(self.eta_motor)))
        self.SFP_W_per_m3s = self.P_electric_W / qv
        return self.P_electric_W

    # ------------------------------------------------------------------ energie
    def _heures(self, hours_per_year):
        """Heures retenues : l'argument, sinon ``self.hours_per_year``."""
        heures = self.hours_per_year if hours_per_year is None else hours_per_year
        if heures is None or not (heures > 0 and math.isfinite(heures)):
            self.energy_kWh_year = None
            raise ValueError('heures_par_an doit etre > 0 (recu %r)' % (heures,))
        return float(heures)

    def _retenir_mode(self, charge, hours_per_year):
        self._charge = charge
        self._heures_imposees = hours_per_year
        self._heures_attribut = self.hours_per_year

    def energy_kWh(self, hours_per_year=None):
        """Energie annuelle a debit constant (kWh/an)."""
        heures = self._heures(hours_per_year)
        self.puissance_electrique()
        self.energy_kWh_year = self.P_electric_W * heures / 1000.0
        self._retenir_mode(None, hours_per_year)
        return self.energy_kWh_year

    def energy_kWh_variateur(self, charge_moyenne, hours_per_year=None):
        """Energie annuelle quand le debit est tenu par VARIATION DE VITESSE.

        ``charge_moyenne`` est le rapport de debit moyen (0-1). La puissance
        suit la loi cubique (``P ~ N^3``, handbook ch.6) -- hypothese DECLAREE :
        elle ne vaut que si le debit est reduit par la vitesse, pas par un
        registre d'equilibrage (qui dissiperait la difference).
        """
        if not 0.0 < float(charge_moyenne) <= 1.0:
            self.energy_kWh_year = None
            raise ValueError('charge_moyenne doit etre dans ]0 ; 1]')
        heures = self._heures(hours_per_year)
        self.puissance_electrique()
        self.energy_kWh_year = (self.P_electric_W * float(charge_moyenne) ** 3
                                * heures / 1000.0)
        self._retenir_mode(float(charge_moyenne), hours_per_year)
        return self.energy_kWh_year

    def cout_annuel(self, prix_EUR_par_kWh, hours_per_year=None):
        """Cout annuel d'electricite (EUR/an), au prix saisi.

        L'energie est recalculee sur les reglages courants, dans le dernier
        mode demande : apres ``energy_kWh_variateur(0.8)``, le cout reste celui
        du variateur a 80 %, y compris si ``hours_per_year`` est donne ici.
        Sans ``hours_per_year`` : les heures du dernier appel d'energie, ou
        ``self.hours_per_year`` s'il a ete modifie depuis.
        """
        if prix_EUR_par_kWh is None or prix_EUR_par_kWh <= 0:
            raise ValueError('prix_EUR_par_kWh doit etre > 0')
        if hours_per_year is None and self.hours_per_year == self._heures_attribut:
            hours_per_year = self._heures_imposees
        if self._charge is None:
            self.energy_kWh(hours_per_year)
        else:
            self.energy_kWh_variateur(self._charge, hours_per_year)
        return self.energy_kWh_year * float(prix_EUR_par_kWh)

    # ------------------------------------------------------------------ calcul
    def calculate(self):
        """Calcule P, SFP et l'energie annuelle a ``hours_per_year``."""
        self.citations = [
            cite('ashrae_hvac_systems_equipment_2024', chapter=21,
                 section='Fans', note='P = Q dP / rendement ; loi cubique en '
                                      'variation de vitesse.'),
            cite('merigoux_1999_bm4500', page='28-29',
                 note='§ 3.4 exemple general : 2,78 m3/s, 800 Pa, eta 0,73, '
                      '3 kW lus, +5 % de transmission (validation).'),
            cite('simpson_marchi_2013', page='4-5',
                 note='eq. (3c) P ~ N^3 a rendement constant ; limite Table 1.')]
        self.puissance_electrique()
        self.energy_kWh(self.hours_per_year)
        self.df = pd.DataFrame(
            {'FanPower': [self.Timestamp, self.Qv_m3_s, self.delta_P_total,
                          self.eta_fan, self.P_shaft_W, self.P_electric_W,
                          self.SFP_W_per_m3s, self.hours_per_year,
                          self.energy_kWh_year]},
            index=['Timestamp', 'Qv (m3/s)', 'dP total (Pa)', 'eta ventilateur',
                   'P arbre (W)', 'P electrique (W)', 'SFP (W/(m3/s))',
                   'heures/an', 'energie (kWh/an)'])
        return self.P_electric_W

