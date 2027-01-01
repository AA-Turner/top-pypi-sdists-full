# -*- coding: utf-8 -*-
"""Mur composite : resistances thermiques en serie.

METHODE -- SOURCE
------------------
Cengel & Ghajar, *Heat and Mass Transfer*, 5e ed. SI (2015), **ch. 3** :
reseau de resistances en serie (R = L/kA pour une couche, R = 1/hA pour un
echange de surface), temperatures d'interface deduites de proche en proche.

Deux cas resolus de l'ouvrage servent de reference et sont **reproduits** par
`test/HeatTransfer/test_mur_composite_cengel.py` :

* **exemple 3-2 p.151** -- simple vitrage 8 mm : Q = 266 W, face interieure
  a -2,2 degC ;
* **exemple 3-3 p.152** -- double vitrage 4/10/4 : Q = 69,2 W, face interieure
  a 14,2 degC.

Le reseau du module retrouve les deux, ainsi que le profil de temperature.

LAME D'AIR EN CAVITE -- OPTION ``lame_air='cavite'`` (08/12/2026)
------------------------------------------------------------------
Par defaut, une couche « Air » recoit la table NON CITEE ci-dessous (ecarts
n. 2 et 3) ; une couche d'air saisie avec sa conductivite est, elle, en
conduction pure. L'option ``add_layer(..., material='Air', lame_air='cavite',
hauteur=H, emissivites=(e1, e2), orientation=...)`` traite la lame comme un
FLUIDE : convection naturelle d'enceinte (Cengel & Ghajar 2015 § 9-4,
eq. 9-41, 9-47, 9-52 a 9-55) + rayonnement entre faces
(``ThermalNetwork.RadiationExchange``, eq. 13-36), recalcules sur les
temperatures de faces par un point fixe a statut mesure. VALIDATION
(test/HeatTransfer/test_composite_wall_lame_cavite_cengel_9.py) :
Example 9-4 p. 557-558 -- Ra 1,050e4, Nu 1,40, 27,07 W pour 27,1 avec les
proprietes de l'ouvrage (27,7 W avec CoolProp, +2,2 %) ; Table 9-3 (b)
p. 569 -- lame de 6 mm, 24 valeurs a +2,6 / +5,1 % ; Example 9-8 p. 574-575
-- U centre de vitrage 3,50 pour 3,46 (+1,3 %). Le defaut reste identique
au bit pres.

ECART de ``'cavite'`` a la table 3 d'ASHRAE Fundamentals 2021 (ch. 26,
p. 26.14-26.15), mesure le 23/12/2026 (VB76) : avec une face reflechissante
(emissivite equivalente 0,05) la resistance est TROP FORTE de 19 a 34 %
(verticale 40 mm, H = 1,5 m, 10 degC / 16,7 K : 0,52 pour 0,43 ; descendant
90 mm, -17,8 degC / 11,1 K : 2,25 pour 1,68, l'hypothese Nu = 1 y est
optimiste ; montant 90 mm, memes temperatures : 0,45 pour 0,38). Avec 0,82,
+3 a +8 % aux memes cas. De plus une lame verticale de 16 a 20 mm, haute de
1,2 m, sous 3 a 15 K d'ecart est refusee (aucune correlation de l'ouvrage).

LAME D'AIR TABULEE -- OPTION ``lame_air='ashrae'`` (VB76, 23/12/2026)
----------------------------------------------------------------------
``add_layer(e, material='Air', lame_air='ashrae', emissivites=(e1, e2),
orientation=...)`` interpole cette table 3, convection et rayonnement compris
(module ``HeatTransfer.air_space_ashrae`` : interpolation, coquilles, limites).
Pas de hauteur. Temperature moyenne et ecart viennent du meme point fixe a
statut mesure ; hors table, ``calculate()`` refuse et vide ses resultats, en
particulier sous 5,6 K d'ecart aux faces (frequent derriere un isolant).

REGIME DYNAMIQUE -- SOURCE
--------------------------
``reponse_frequentielle`` et ``reduire_3r2c`` : S. Wang & X. Xu,
*International Journal of Thermal Sciences* 45 (2006) 419-432,
doi:10.1016/j.ijthermalsci.2005.06.009. Verification dans
``test/HeatTransfer/test_mur_composite_3r2c.py``.

CE QUI N'EST PAS CITE -- ET NE PEUT PAS L'ETRE POUR L'INSTANT
--------------------------------------------------------------
1. **Les 26 conductivites de `MATERIALS`** (13 materiaux x 2 langues) n'ont
   aucune source. Ce sont des valeurs de la pratique francaise du batiment ;
   l'invariant n. 1 du depot en fait une dette, pas une valeur par defaut.
2. **La table des lames d'air** `RESISTANCES_LAME_AIR` : 0,11 / 0,13 / 0,14 /
   0,16 m^2.K/W. Origine plausible : EN ISO 6946, **non detenue** (absente des
   152 PDF de la racine `__Normes__`, verifie le 15/09/2026). Aucune valeur ne
   peut donc en etre citee -- ni confirmee, ni corrigee.

   Ces valeurs ne modelisent PAS la meme chose que l'exemple 3-3, qui traite la
   lame en **conduction pure** ; une lame reelle transmet aussi par rayonnement
   et convection, donc resiste MOINS. Le sens de l'ecart est physiquement juste
   (0,14 contre 0,385 m^2.K/W pour 10 mm), sa valeur reste invérifiable.

3. **La derniere tranche n'a pas de borne haute** : au-dela de 11 mm, toute
   epaisseur recoit 0,16 m^2.K/W. Une lame d'un metre en recoit donc autant
   qu'une lame de douze millimetres, la ou la seule conduction en donnerait
   38,5. ECART DOCUMENTE, NON CORRIGE : le plafonnement est physiquement
   attendu (la convection prend le relais), mais sa borne et sa valeur
   appartiennent a la norme non detenue.
"""
import pandas as pd

from HeatTransfer.air_space_ashrae import (ORIENTATIONS as ORIENTATIONS_ASHRAE,
                                           emissivite_equivalente,
                                           resistance_lame_air_ashrae)
from ThermodynamicCycles.References import cite

#: Source du regime dynamique (reponse en frequence et reduction 3R2C).
CITATION_3R2C = cite('wang_xu_2006', section='section 3, eq. 8-30',
                     page='420-424')

#: Resistances des lames d'air NON VENTILEES, en m^2.K/W, par tranche
#: d'epaisseur (borne haute incluse). NON CITEES -- voir l'en-tete de module.
#: `None` en borne haute = pas de limite, ce qui est justement le defaut n. 3.
RESISTANCES_LAME_AIR = (
    (0.005, 0.007, 0.11),
    (0.007, 0.009, 0.13),
    (0.009, 0.011, 0.14),
    (0.011, None, 0.16),
)


def resistance_lame_air(epaisseur):
    """Resistance d'une lame d'air non ventilee, table NON CITEE ci-dessus."""
    for mini, maxi, resistance in RESISTANCES_LAME_AIR:
        if epaisseur < mini:
            continue
        if maxi is None or epaisseur <= maxi:
            return resistance
    raise ValueError("Invalid thickness for air gap.")


# ---------------------------------------------------------------------- #
# Lame d'air en CAVITE : convection naturelle + rayonnement (option)
# ---------------------------------------------------------------------- #
#: Corrélations d'enceinte rectangulaire : Çengel & Ghajar 2015, ch. 9 § 9-4.
CITATION_ENCEINTE = cite('cengel_2015', chapter=9,
                         section='9-4, eq. 9-41 a 9-43, 9-47, 9-52 a 9-55',
                         page='553-555')

ORIENTATIONS_LAME = ('verticale', 'horizontale_flux_montant',
                     'horizontale_flux_descendant')


def nusselt_enceinte(Ra, Pr, H_sur_L=None, orientation='verticale'):
    """Nusselt d'une enceinte rectangulaire (Çengel & Ghajar 2015, § 9-4).

    * ``horizontale_flux_descendant`` (face chaude en haut) : Nu = 1, pas de
      courant de convection (p. 554) ;
    * ``horizontale_flux_montant`` : Hollands et al. (1976), éq. 9-47,
      Ra < 1e8 ;
    * ``verticale`` (``H_sur_L`` = hauteur / épaisseur) : éq. 9-52
      (1 <= H/L < 2), 9-53 (2 <= H/L < 10, Ra < 1e10), 9-54 (10 <= H/L <= 40,
      1e4 <= Ra <= 1e7) et 9-55 (10 <= H/L <= 40, 1e7 < Ra <= 1e9).
      HYPOTHÈSE DÉCLARÉE : Ra·Pr/(0,2 + Pr) <= 1e3 (seuil inférieur de
      l'éq. 9-52) -> Nu = 1, conduction pure ; elle retrouve la Table 9-3 (b)
      de l'ouvrage (lame de 6 mm) à +2,6 / +5,1 %.

    Hors de ces domaines : ``ValueError`` (H/L > 40 demanderait ElSherbiny,
    Raithby & Hollands 1982, non détenu)."""
    Ra, Pr = float(Ra), float(Pr)
    if orientation not in ORIENTATIONS_LAME:
        raise ValueError("lame d'air : orientation %r inconnue (%s)."
                         % (orientation, ", ".join(ORIENTATIONS_LAME)))
    if orientation == 'horizontale_flux_descendant':
        return 1.0
    if orientation == 'horizontale_flux_montant':
        if Ra >= 1e8:
            raise ValueError("lame d'air horizontale : Ra = %.3g >= 1e8, hors "
                             "du domaine de l'éq. 9-47." % Ra)
        a = max(0.0, 1.0 - 1708.0 / Ra) if Ra > 0 else 0.0
        b = max(0.0, Ra ** (1.0 / 3.0) / 18.0 - 1.0)
        return 1.0 + 1.44 * a + b
    if H_sur_L is None or H_sur_L < 1.0:
        raise ValueError("lame d'air verticale : H/L = %r, les corrélations de "
                         "l'ouvrage demandent H/L >= 1." % (H_sur_L,))
    x = Ra * Pr / (0.2 + Pr)
    if x <= 1e3:
        return 1.0                     # conduction : H/L n'intervient pas
    if H_sur_L > 40.0:
        raise ValueError("lame d'air verticale : H/L = %.1f > 40 et "
                         "Ra·Pr/(0,2+Pr) = %.3g > 1e3, hors des éq. 9-52 à 9-55 "
                         "(ElSherbiny et al. 1982, non détenu, couvrirait ce cas)."
                         % (H_sur_L, x))
    if H_sur_L < 2.0:
        return 0.18 * x ** 0.29
    if H_sur_L < 10.0:
        if Ra >= 1e10:
            raise ValueError("lame d'air verticale : Ra = %.3g >= 1e10 (éq. 9-53)." % Ra)
        return 0.22 * x ** 0.28 * H_sur_L ** -0.25
    if 1e4 <= Ra <= 1e7:
        return 0.42 * Ra ** 0.25 * Pr ** 0.012 * H_sur_L ** -0.3
    if 1e7 < Ra <= 1e9:
        return 0.046 * Ra ** (1.0 / 3.0)
    raise ValueError("lame d'air verticale : Ra = %.3g, H/L = %.1f : aucune "
                     "corrélation de l'ouvrage (éq. 9-54 : 1e4 <= Ra <= 1e7)."
                     % (Ra, H_sur_L))


def proprietes_air(T_moy_K, P=101325.0):
    """``(k, nu, Pr)`` de l'air sec à la température moyenne de la lame
    (CoolProp), comme le demande l'ouvrage (p. 553)."""
    import CoolProp.CoolProp as CP
    k = CP.PropsSI('L', 'T', T_moy_K, 'P', P, 'Air')
    nu = CP.PropsSI('V', 'T', T_moy_K, 'P', P, 'Air') / CP.PropsSI('D', 'T', T_moy_K, 'P', P, 'Air')
    pr = CP.PropsSI('PRANDTL', 'T', T_moy_K, 'P', P, 'Air')
    return k, nu, pr


def h_lame_air_cavite(epaisseur, T1_C, T2_C, hauteur=None, emissivites=None,
                      orientation='verticale', proprietes=None, g=None):
    """Coefficient d'échange de la lame (W/m²·K) = convection + rayonnement.

    * convection : h_c = k·Nu/L (éq. 9-41), Nu de :func:`nusselt_enceinte`,
      propriétés à (T1 + T2)/2, β = 1/T_moy ;
    * rayonnement : deux faces parallèles grises, ``emissivites = (ε1, ε2)``,
      par ``ThermalNetwork.RadiationExchange`` (Çengel éq. 13-36, F12 = 1) ;
      ``None`` = rayonnement NON compté (cas de l'Example 9-4).

    ``proprietes`` = ``(k, nu, Pr)`` imposés (sinon CoolProp) ; ``g`` : par
    défaut ``scipy.constants.g``. Rend ``(h_total, h_conv, h_ray, Nu, Ra)``."""
    from scipy.constants import g as g0
    L = float(epaisseur)
    if L <= 0:
        raise ValueError("lame d'air : épaisseur nulle ou négative.")
    t1, t2 = float(T1_C) + 273.15, float(T2_C) + 273.15
    tm = 0.5 * (t1 + t2)
    k, nu, pr = proprietes if proprietes is not None else proprietes_air(tm)
    ra = (g0 if g is None else float(g)) / tm * abs(t1 - t2) * L ** 3 / nu ** 2 * pr
    h_l = None if hauteur is None else float(hauteur) / L
    nusselt = nusselt_enceinte(ra, pr, h_l, orientation)
    h_conv = k * nusselt / L
    h_ray = 0.0
    if emissivites is not None:
        from HeatTransfer.ThermalNetwork import RadiationExchange
        e1, e2 = emissivites
        q, dqa, _dqb = RadiationExchange(e1, 1.0, e2, 1.0, 1.0).heat_flow(t1, t2)
        h_ray = dqa if t1 == t2 else q / (t1 - t2)
    return h_conv + h_ray, h_conv, h_ray, nusselt, ra


def parse_layers(spec):
    """Lit « epaisseur_mm|lambda_ou_materiau ; ... » -> [(epaisseur_m, lambda | None, materiau | None)].

    Les couches se donnent de l'AIR EXTERIEUR (cote Te) vers l'interieur (cote Ti),
    comme `Object.add_layer`. La conductivite est un nombre (W/m.K) ou le nom d'un
    materiau de `Object.MATERIALS` ; « Air » = lame d'air non ventilee.
    Exemple : ``"1|50 ; 100|Laine de verre ; 5|50"``. Leve ValueError sur une ligne illisible.
    """
    out = []
    for raw in str(spec or "").replace("\n", ";").split(";"):
        raw = raw.strip()
        if not raw:
            continue
        parts = [x.strip() for x in raw.split("|")]
        if len(parts) != 2:
            raise ValueError("Couche illisible : %r (attendu « epaisseur_mm|lambda_ou_materiau »)" % raw)
        epaisseur = float(parts[0].replace(",", ".")) / 1000.0
        try:
            out.append((epaisseur, float(parts[1].replace(",", ".")), None))
        except ValueError:
            out.append((epaisseur, None, parts[1]))
    return out


class Object:
    MATERIALS = {
        'Laine de verre': 0.034,
        'Liège expansé aggloméré au brai': 0.048,
        'Liège expansé pur': 0.043,
        'Parpaings creux': 1.4,
        'Pierre calcaire dure (marbre)': 2.9,
        'Pierre calcaire tendre': 0.95,
        'Pierre granit': 3.5,
        'Polystyrène expansé': 0.047,
        'Polystyrène': 0.03,
        'Polystyrène extrudé': 0.035,
        'Mousse de polyuréthane': 0.03,
        'Plâtre': 0.5,
        'Verre': 1.0,
        'Glass wool': 0.034,
        'Expanded cork agglomerated with pitch': 0.048,
        'Pure expanded cork': 0.043,
        'Hollow concrete blocks': 1.4,
        'Hard limestone (marble)': 2.9,
        'Soft limestone': 0.95,
        'Granite': 3.5,
        'Expanded polystyrene': 0.047,
        'Extruded polystyrene': 0.035,
        'polystyrene': 0.03,
        'Polyurethane foam': 0.03,
        'Plaster': 0.5,
        'Glass': 1.0,
        'Air': None  # Special case for air gap
    }

    INTERFACE = {'titre': 'Paroi multicouche (déperditions)', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'he', 'l': 'Coefficient de convection extérieur', 'u': 'W/(m²·°C)', 'defaut': 23}, {'k': 'hi', 'l': 'Coefficient de convection intérieur', 'u': 'W/(m²·°C)', 'defaut': 8}, {'k': 'Ti', 'l': 'Température intérieure', 'u': '°C', 'defaut': 20}, {'k': 'Te', 'l': 'Température extérieure', 'u': '°C', 'defaut': -10}, {'k': 'A', 'l': 'Surface de la paroi', 'u': 'm²', 'defaut': 10}], 'choix': [], 'resultats': [{'k': 'Q', 'l': 'Flux de chaleur traversant', 'u': 'W'}, {'k': 'R_total', 'l': 'Résistance thermique totale', 'u': 'm²·K/W'}, {'k': 'U_W_m2K', 'l': 'Coefficient de transmission U', 'u': 'W/(m²·K)'}, {'k': 'heat_loss_kW', 'l': 'Déperdition', 'u': 'kW'}, {'k': 'heat_loss_MWh_per_year', 'l': 'Déperdition annuelle', 'u': 'MWh/an'}, {'k': 'T_surface_int_C', 'l': 'Température de surface intérieure', 'u': '°C'}, {'k': 'T_surface_ext_C', 'l': 'Température de surface extérieure', 'u': '°C'}]}

    def __init__(self, he=23, hi=8, Ti=20, Te=-10, A=10):
        self.he = he  # External convection coefficient (W/m².°C)
        self.hi = hi  # Internal convection coefficient (W/m².°C)
        self.Ti = Ti  # Internal temperature (°C)
        self.Te = Te  # External temperature (°C)
        self.A = A  # Area of the wall (m²)
        self.Q=None
        self.R_total=None
        self.layers = []
        self.df = pd.DataFrame()
        # Inertie thermique : INACTIVE par defaut. `_capacite_J_K` reste None
        # tant que `activer_inertie()` n'a pas ete appelee, de sorte que le
        # regime etabli (calculate) est exactement celui d'avant.
        self._capacite_J_K = None
        self._inertie_active = False
        self.inertie_avertissements = []
        # Resultats de reduire_3r2c() (None tant qu'elle n'est pas appelee)
        self.R1_m2K_W = self.R3_m2K_W = self.R5_m2K_W = None
        self.C2_J_m2K = self.C4_J_m2K = None
        self.ecart_frequentiel_3r2c = None

    def add_layer(self, thickness, conductivity=None, material=None,
                  capacite_volumique=None, lame_air='table', hauteur=None,
                  emissivites=None, orientation='verticale'):
        """
        Add a layer to the composite wall.

        :param thickness: Thickness of the layer (m)
        :param conductivity: Thermal conductivity of the layer (W/m.°C)
        :param material: Name of the material
        :param capacite_volumique: Capacité thermique volumique rho*cp
            (J/(m3.K)), FACULTATIVE. Elle n'est utilisée que si l'inertie est
            activée par ``activer_inertie()`` ; sans elle, le régime établi
            reste exactement celui d'avant. Aucune valeur par défaut n'est
            inventée : voir l'en-tête du module sur les données non citées.
        :param lame_air: pour ``material='Air'`` seulement. ``'table'``
            (défaut, inchangé) : table non citée ``RESISTANCES_LAME_AIR``.
            ``'cavite'`` : convection naturelle d'enceinte + rayonnement
            (:func:`h_lame_air_cavite`), recalculés sur les températures
            de faces dans ``calculate()`` ; ``hauteur`` (m) requise en
            ``orientation='verticale'``, ``emissivites=(ε1, ε2)`` (``None`` :
            rayonnement non compté).
            ``'ashrae'`` : table 3 d'ASHRAE Fundamentals 2021 ch. 26
            (:mod:`HeatTransfer.air_space_ashrae`) ; ``emissivites`` requises,
            ``orientation`` parmi ``ORIENTATIONS_ASHRAE`` (45° compris),
            ``hauteur`` sans effet. Résistance connue après ``calculate()``.
        """
        self.Q = None                # résultat périmé : summary() recalcule (VB49)
        if material == 'Air' and lame_air == 'ashrae':
            if emissivites is None:
                raise ValueError("lame d'air ASHRAE : 'emissivites' = (ε1, ε2) "
                                 "requises (la table 3 compte le rayonnement).")
            e_eq = emissivite_equivalente(*emissivites)
            # refuse ici épaisseur, émissivité et orientation hors table
            resistance_lame_air_ashrae(thickness, 10.0, 5.6, e_eq, orientation)
            self.layers.append({'material': 'Air', 'thickness': thickness,
                                'resistance': None, 'lame_air': 'ashrae',
                                'emissivites': emissivites,
                                'emissivite_equivalente': e_eq,
                                'orientation': orientation,
                                'capacite_volumique': capacite_volumique})
            return
        if material == 'Air' and lame_air == 'cavite':
            if orientation not in ORIENTATIONS_LAME:
                raise ValueError("lame d'air : orientation %r inconnue." % (orientation,))
            if orientation == 'verticale' and hauteur is None:
                raise ValueError("lame d'air verticale en cavité : 'hauteur' requise "
                                 "(rapport d'aspect H/L des corrélations).")
            h0 = h_lame_air_cavite(thickness, 10.0, 10.0, hauteur, emissivites,
                                   orientation)[0]
            self.layers.append({'material': 'Air', 'thickness': thickness,
                                'resistance': 1.0 / h0, 'lame_air': 'cavite',
                                'hauteur': hauteur, 'emissivites': emissivites,
                                'orientation': orientation,
                                'capacite_volumique': capacite_volumique})
            return
        if material == 'Air' and lame_air != 'table':
            raise ValueError("lame d'air : lame_air=%r inconnu ('table', 'cavite' ou 'ashrae')."
                             % (lame_air,))
        if material == 'Air':
            resistance = resistance_lame_air(thickness)
            self.layers.append({'material': 'Air', 'resistance': resistance,
                                'capacite_volumique': capacite_volumique})
        else:
            if material:
                conductivity = self.MATERIALS.get(material)
                if conductivity is None:
                    raise ValueError(f"Material '{material}' not found in the database.")
            if conductivity is None:
                raise ValueError("Either conductivity or material must be provided.")
            resistance = thickness / conductivity
            self.layers.append({'material': material, 'thickness': thickness,
                                'conductivity': conductivity,
                                'resistance': resistance,
                                'capacite_volumique': capacite_volumique})



    def capacite_thermique(self):
        """Capacité thermique de la paroi, en J/K, ou ``None`` si non activée.

        Elle vaut ``C = A * somme(rho*cp_i * e_i)`` sur les couches qui portent
        une capacité volumique. Tant que ``activer_inertie()`` n'a pas été
        appelée, elle vaut ``None`` : le modèle reste purement stationnaire et
        aucun résultat existant ne change.
        """
        return getattr(self, '_capacite_J_K', None)

    def activer_inertie(self):
        """Active le régime transitoire : calcule la capacité ``C`` de la paroi.

        **Refus explicite** : si une couche massique n'a pas reçu sa capacité
        volumique à ``add_layer(capacite_volumique=...)``, la méthode lève et
        nomme les couches fautives. La bibliothèque n'invente pas les rho*cp
        des matériaux de construction — même raison que pour les conductivités
        (voir l'en-tête du module).

        Les lames d'air n'ont pas de capacité utile : elles sont ignorées, ce
        qui est signalé dans ``inertie_avertissements``.
        """
        manquantes = []
        self.inertie_avertissements = []
        capacite = 0.0
        for couche in self.layers:
            if couche.get('material') == 'Air':
                self.inertie_avertissements.append(
                    "lame d'air ignoree dans la capacite : sa masse d'air est "
                    "negligeable devant celle des couches solides")
                continue
            cv = couche.get('capacite_volumique')
            epaisseur = couche.get('thickness')
            if cv is None:
                manquantes.append("'%s'" % couche.get('material'))
                continue
            if epaisseur is None:
                manquantes.append("'%s' (epaisseur inconnue)" % couche.get('material'))
                continue
            if cv <= 0:
                raise ValueError(
                    "capacite volumique non positive pour '%s' (%r)"
                    % (couche.get('material'), cv))
            capacite += cv * epaisseur * self.A

        if manquantes:
            raise ValueError(
                "inertie impossible : aucune capacite volumique fournie pour %s. "
                "Renseigner add_layer(..., capacite_volumique=rho*cp en J/(m3.K)) "
                "-- la bibliotheque ne devine pas cette donnee (voir l'en-tete "
                "du module)." % ", ".join(manquantes))

        self._capacite_J_K = capacite
        self._inertie_active = True
        return capacite

    def desactiver_inertie(self):
        """Revient au régime établi : la capacité repasse à ``None``."""
        self._capacite_J_K = None
        self._inertie_active = False
        return None

    def pas_de_temps(self, dt_s, Q_net_W):
        """Avance la paroi de ``dt_s`` avec le flux net reçu (W).

        Modèle **à une capacité** : toute la masse est à ``Ti`` et l'on intègre
        ``C dTi/dt = Q_net``. C'est l'hypothèse dite « de masse concentrée » ;
        elle est fausse dès qu'on veut le gradient interne d'une paroi épaisse,
        qui demande plusieurs nœuds (méthode nodale, EN ISO 13786).

        Le flux ``Q_net`` est celui que l'utilisateur calcule : le bilan
        stationnaire ``Q`` de ``calculate()`` plus les apports qu'il veut.
        """
        if self._capacite_J_K is None:
            raise ValueError(
                "inertie non activee : appeler activer_inertie() avant "
                "pas_de_temps()")
        if dt_s <= 0:
            raise ValueError("pas de temps nul ou negatif")
        self.Ti = self.Ti + Q_net_W * dt_s / self._capacite_J_K
        return self.Ti

    def _saisies(self):
        """Ce dont depend le resultat : compare par summary() (VB131)."""
        return (self.he, self.hi, self.Ti, self.Te, self.A,
                tuple((c['resistance'], c.get('thickness'), c.get('hauteur'), c.get('emissivites'),
                       c.get('orientation')) for c in self.layers))

    def calculate(self):
        """
        Calculate the heat transfer through the composite wall and the temperature at each layer interface.
        :return: Heat transfer (W) and list of temperatures at each layer interface
        """
        if any(c.get('lame_air') in ('cavite', 'ashrae') for c in self.layers):
            try:
                self._resoudre_cavites()
            except ValueError:
                self.Q = self.R_total = None
                self.df = pd.DataFrame()
                for c in self.layers:
                    if c.get('lame_air') == 'ashrae':
                        c['resistance'] = None
                raise
        # Résistances de convection
        R_e = 1 / self.he
        R_i = 1 / self.hi

        # Calcul des résistances des couches
        R_layers = [layer['resistance'] for layer in self.layers]

        # Résistance totale
        self.R_total = R_e + R_i + sum(R_layers)


        # Coefficient de transmission thermique
        U = 1 / self.R_total

        # Flux thermiself.Que total
        self.Q = U * self.A * (self.Ti - self.Te)

        # Calcul des températures aux interfaces des couches
        temperatures = [self.Te]
        current_temperature = self.Te

 # Température de la paroi exterieure après résistance convective
        T_paroi_externe = self.Te + (self.Q * R_e / self.A)
        temperatures.append(T_paroi_externe)

        # Températures aux interfaces des couches
        current_temperature = T_paroi_externe
        for R_layer in R_layers:
            delta_T = self.Q * R_layer / self.A
            current_temperature += delta_T
            temperatures.append(current_temperature)

        # Ajout de la température extérieure
        temperatures.append(self.Ti)

                # Création du DataFrame des résultats
        self.df = pd.DataFrame({
            'Épaisseur (m)': [None] + [layer.get('thickness', None) for layer in self.layers] + [None],
            'Matériau': ['Air extérieur'] + [layer.get('material', 'Air') for layer in self.layers] + ['Air intérieur'],
            'Conductivité (W/m.°C)': [None] + [layer.get('conductivity', None) for layer in self.layers] + [None],
            'Résistance (m².°C/W)': [R_e] + [layer['resistance'] for layer in self.layers] + [R_i],
            'Température entrée (°C)': temperatures[:-1],  # Température avant la couche
    'Température sortie (°C)': temperatures[1:] ,  # Température après la couche
     'Q (W)': [self.Q] * (len(self.layers) + 2),    # Répéter la valeur de Q pour toutes les lignes
    'A (m²)': [self.A] * (len(self.layers) + 2)    # Répéter la valeur de A pour toutes les lignes
        })

        self._saisies_calculees = self._saisies()
        return self.df

    def _resoudre_cavites(self, tol=1e-10, iter_max=200):
        """Point fixe sur les résistances des lames en cavité ou ASHRAE (elles dépendent
        des températures de leurs faces). Statut MESURÉ : ``statut_cavites``
        ('converged' ou 'not_converged'), ``residu_cavites`` (écart relatif
        maximal des résistances au dernier tour), ``iterations_cavites``."""
        residu = None
        lames_ashrae = [c for c in self.layers if c.get('lame_air') == 'ashrae']
        for c in lames_ashrae:                  # même départ à chaque calcul
            c['resistance'] = resistance_lame_air_ashrae(
                c['thickness'], 10.0, 5.6, c['emissivite_equivalente'],
                c['orientation'])
        for n in range(1, iter_max + 1):
            r_e, r_i = 1.0 / self.he, 1.0 / self.hi
            r_c = [c['resistance'] for c in self.layers]
            q = (self.Ti - self.Te) / (r_e + r_i + sum(r_c))
            t = self.Te + q * r_e
            residu = 0.0
            for c, rc in zip(self.layers, r_c):
                t_suiv = t + q * rc
                if c.get('lame_air') == 'cavite':
                    h = h_lame_air_cavite(c['thickness'], t, t_suiv, c['hauteur'],
                                          c['emissivites'], c['orientation'])
                    c['resistance'] = 1.0 / h[0]
                    c['h_conv'], c['h_ray'], c['Nu'], c['Ra'] = h[1:]
                    residu = max(residu, abs(c['resistance'] - rc) / rc)
                elif c.get('lame_air') == 'ashrae':
                    # au bord de la table pendant les itérations, relu ensuite
                    c['T_moy_C'], c['ecart_K'] = 0.5 * (t + t_suiv), abs(t_suiv - t)
                    c['resistance'] = resistance_lame_air_ashrae(
                        c['thickness'], c['T_moy_C'], c['ecart_K'],
                        c['emissivite_equivalente'], c['orientation'], borner=True)
                    residu = max(residu, abs(c['resistance'] - rc) / rc)
                t = t_suiv
            if residu <= tol:
                for c in lames_ashrae:          # refuse un état final hors table
                    resistance_lame_air_ashrae(
                        c['thickness'], c['T_moy_C'], c['ecart_K'],
                        c['emissivite_equivalente'], c['orientation'])
                self.statut_cavites, self.residu_cavites = 'converged', residu
                self.iterations_cavites = n
                return
        self.statut_cavites, self.residu_cavites = 'not_converged', residu
        self.iterations_cavites = iter_max

    # ------------------------------------------------------------------ #
    # Regime dynamique : reponse en frequence et reduction en 3R2C
    # ------------------------------------------------------------------ #
    #: Pulsations de l'ajustement (rad/s) : 10^-8 a 10^-3, 10 points par
    #: decade (51). Wang & Xu (2006), section 3.3, p.423-424.
    PULSATIONS_3R2C = tuple(10.0 ** (-8 + i / 10.0) for i in range(51))

    def couches_dynamiques(self):
        """``[(resistance m2.K/W, capacite surfacique J/(m2.K))]``, de
        l'exterieur vers l'interieur. Une lame d'air n'a pas de capacite ; une
        couche sans ``capacite_volumique`` est refusee (``0`` declare
        explicitement une couche sans masse)."""
        if not self.layers:
            raise ValueError("paroi sans couche")
        couches = []
        for couche in self.layers:
            r = couche['resistance']
            if r is None:
                raise ValueError("lame d'air ASHRAE : resistance inconnue avant "
                                 "calculate() (elle depend des temperatures)")
            cv = couche.get('capacite_volumique')
            if couche.get('material') == 'Air':
                couches.append((r, 0.0))
                continue
            if cv is None:
                raise ValueError(
                    "regime dynamique : capacite volumique manquante pour la "
                    "couche %r (add_layer(..., capacite_volumique=rho*cp) ; 0 "
                    "pour une couche sans masse)" % (couche.get('material'),))
            if cv < 0:
                raise ValueError("capacite volumique negative : %r" % (cv,))
            couches.append((r, cv * couche['thickness']))
        return couches

    #: Ancien nom prive, conserve pour les appelants existants.
    _couches_dynamiques = couches_dynamiques

    def reponse_frequentielle(self, pulsations):
        r"""Fonctions de transfert THEORIQUES de la paroi, en W/(m2.K).

        Matrice de transmission de la paroi multicouche, films ``hi`` et ``he``
        compris : :math:`[T_{int}, q_{int}] = M(j\omega)\,[T_{ext}, q_{ext}]`.
        Wang & Xu (2006), eq. 8 a 19. Rend un tableau complexe de 3 lignes
        ``(G_X, G_Y, G_Z)`` = ``(A/B, 1/B, D/B)`` (externe, traversante,
        interne). En regime etabli, ``-G_Y`` tend vers U.
        """
        import numpy as np

        s = 1j * np.asarray(pulsations, dtype=float)
        if np.any(s.imag <= 0):
            raise ValueError("pulsations strictement positives attendues")
        un, zero = np.ones_like(s), np.zeros_like(s)

        def resistance(r):
            return un, -r * un, zero, un

        def produit(m, n):
            return (m[0] * n[0] + m[1] * n[2], m[0] * n[1] + m[1] * n[3],
                    m[2] * n[0] + m[3] * n[2], m[2] * n[1] + m[3] * n[3])

        m = resistance(1.0 / self.hi)
        for r, c in reversed(self.couches_dynamiques()):
            if c == 0:
                couche = resistance(r)
            else:
                # x = sqrt(s R C), avec R = L/lambda et C = rho cp L
                x = np.sqrt(s * r * c)
                couche = (np.cosh(x), -r * np.sinh(x) / x,
                          -x * np.sinh(x) / r, np.cosh(x))
            m = produit(m, couche)
        m = produit(m, resistance(1.0 / self.he))
        return np.array((m[0] / m[1], 1.0 / m[1], m[3] / m[1]))

    @staticmethod
    def reponse_frequentielle_3r2c(pulsations, R1, C2, R3, C4, R5):
        """Memes fonctions de transfert pour le reseau 3R2C ``exterieur - R1 -
        (C2) - R3 - (C4) - R5 - interieur``. Wang & Xu (2006), eq. 20 a 28."""
        import numpy as np

        s = 1j * np.asarray(pulsations, dtype=float)
        # [[1, -R3], [-C4 s, C4 R3 s + 1]] x [[1, -R1], [-C2 s, C2 R1 s + 1]]
        a = 1 + R3 * C2 * s
        b = -R1 - R3 * (C2 * R1 * s + 1)
        c = -C4 * s - (C4 * R3 * s + 1) * C2 * s
        d = C4 * s * R1 + (C4 * R3 * s + 1) * (C2 * R1 * s + 1)
        # puis le film interieur [[1, -R5], [0, 1]] a gauche
        a, b = a - R5 * c, b - R5 * d
        return np.array((a / b, 1.0 / b, d / b))

    def reduire_3r2c(self):
        r"""Reduit la paroi a 3 resistances et 2 capacites (par m2).

        ``exterieur - R1 - (C2) - R3 - (C4) - R5 - interieur``, films compris.
        Wang & Xu (2006), section 3 : R1 + R3 + R5 = R totale et C2 + C4 = C
        totale ; (R1, R5, C4) minimisent l'ecart d'amplitude ET de phase aux
        trois fonctions de transfert theoriques sur
        :attr:`PULSATIONS_3R2C`, poids unitaires (eq. 29).

        ECART DE METHODE DECLARE : les auteurs optimisent par algorithme
        genetique ; ici ``scipy`` (evolution differentielle a graine fixe puis
        Nelder-Mead), donc un resultat reproductible. La valeur atteinte de
        l'objectif est publiee dans ``ecart_frequentiel_3r2c`` ; l'optimum
        global n'est pas demontre.

        Remplit ``R1_m2K_W``, ``C2_J_m2K``, ``R3_m2K_W``, ``C4_J_m2K``,
        ``R5_m2K_W`` et les rend en dictionnaire. Les couches et le regime
        etabli (:meth:`calculate`) ne sont pas modifies.
        """
        import numpy as np
        from scipy.optimize import differential_evolution, minimize

        couches = self.couches_dynamiques()
        r_tot = 1.0 / self.he + 1.0 / self.hi + sum(r for r, _ in couches)
        c_tot = sum(c for _, c in couches)
        if not c_tot > 0:
            raise ValueError("paroi sans masse : rien a reduire")
        w = np.array(self.PULSATIONS_3R2C)
        theorie = self.reponse_frequentielle(w)

        def parametres(u):
            # u dans ]0,1[^3 : R1 = u0 R, R5 = u1 (R - R1), C4 = u2 C
            R1 = u[0] * r_tot
            R5 = u[1] * (r_tot - R1)
            return (R1, (1 - u[2]) * c_tot, r_tot - R1 - R5, u[2] * c_tot, R5)

        def objectif(u):
            if any(not 1e-6 <= v <= 1 - 1e-6 for v in u):
                return 1e30
            modele = self.reponse_frequentielle_3r2c(w, *parametres(u))
            amplitude = np.abs(np.abs(theorie) - np.abs(modele))
            # difference de phase ramenee dans [-pi ; pi]
            phase = np.abs(np.angle(modele * np.conj(theorie)))
            return float(np.sum(amplitude + phase))

        bornes = [(1e-6, 1 - 1e-6)] * 3
        grossier = differential_evolution(objectif, bornes, seed=0, tol=1e-10,
                                          popsize=30, maxiter=600,
                                          polish=False)
        fin = minimize(objectif, grossier.x, method='Nelder-Mead',
                       options={'xatol': 1e-10, 'fatol': 1e-12,
                                'maxiter': 20000, 'maxfev': 20000})
        meilleur = fin if fin.fun <= grossier.fun else grossier
        R1, C2, R3, C4, R5 = (float(v) for v in parametres(meilleur.x))
        self.R1_m2K_W, self.R3_m2K_W, self.R5_m2K_W = R1, R3, R5
        self.C2_J_m2K, self.C4_J_m2K = C2, C4
        self.ecart_frequentiel_3r2c = float(meilleur.fun)
        return {'R1_m2K_W': R1, 'C2_J_m2K': C2, 'R3_m2K_W': R3,
                'C4_J_m2K': C4, 'R5_m2K_W': R5}

    def thickness_for_heat_loss(self, layer_index, Q_target_W, e_min=0.0, e_max=1.0):
        """Epaisseur (m) de la couche ``layer_index`` qui donne la deperdition
        ``Q_target_W`` (W), les autres couches et les conditions aux limites
        restant celles du mur. Le mur n'est PAS modifie.

        Probleme inverse du reseau en serie de Cengel & Ghajar (2015) ch. 3 :
        Q(e) = A.|Ti - Te| / (R0 + e/k), avec R0 = 1/he + 1/hi + somme des autres
        couches (par unite de surface). Q est strictement decroissante en e et
        l'inversion est **exacte** : e = k.(A.|Ti - Te|/Q - R0). Aucune
        dichotomie n'est necessaire pour une paroi plane.

        Leve ``ValueError`` (jamais d'epaisseur rendue en silence) si :
        la couche est une lame d'air tabulee (resistance non proportionnelle a
        l'epaisseur) ou n'existe pas ; Q_target <= 0 ; Ti = Te ; la cible est
        inatteignable dans [e_min, e_max] (le message donne Q aux deux bornes).
        """
        if not 0 <= layer_index < len(self.layers):
            raise ValueError("Couche %r inexistante (le mur en a %d)." % (layer_index, len(self.layers)))
        layer = self.layers[layer_index]
        k = layer.get('conductivity')
        if not k:
            raise ValueError("La couche %d n'a pas de conductivite (lame d'air tabulee) : "
                             "sa resistance ne depend pas lineairement de l'epaisseur." % layer_index)
        if not Q_target_W > 0:
            raise ValueError("La deperdition cible doit etre strictement positive (recu %r W)." % Q_target_W)
        if not 0 <= e_min < e_max:
            raise ValueError("Bornes d'epaisseur invalides : e_min=%r, e_max=%r." % (e_min, e_max))
        if any(ly.get('lame_air') == 'ashrae' for ly in self.layers):
            raise ValueError("Inversion impossible avec une lame d'air ASHRAE : sa "
                             "resistance depend des temperatures, donc de l'epaisseur.")
        dT = abs(self.Ti - self.Te)
        if dT == 0:
            raise ValueError("Ti = Te : aucune deperdition, aucune epaisseur ne repond a la cible.")
        R0 = 1.0 / self.he + 1.0 / self.hi + sum(
            ly['resistance'] for i, ly in enumerate(self.layers) if i != layer_index)

        def Q_of(e):
            return self.A * dT / (R0 + e / k)

        e = k * (self.A * dT / Q_target_W - R0)
        if not e_min <= e <= e_max:
            raise ValueError(
                "Deperdition cible %.6g W inatteignable pour la couche %d dans [%.6g ; %.6g] m : "
                "Q va de %.6g W (e_min) a %.6g W (e_max) ; epaisseur requise %.6g m."
                % (Q_target_W, layer_index, e_min, e_max, Q_of(e_min), Q_of(e_max), e))
        return e

    def summary(self, hours_per_year=None):
        """Grandeurs de synthese (apres `calculate()`), aussi posees en attributs
        pour que l'IHM PyqtSimulator les propose comme signaux.

        * ``heat_loss_kW`` : deperdition Q (kW), positive de Ti vers Te ;
        * ``U_W_m2K`` : coefficient global 1/R_total ;
        * ``T_surface_ext_C`` : temperature de la face cote air exterieur (peau
          de la paroi) ; ``T_surface_int_C`` : face cote Ti ;
        * ``heat_loss_MWh_per_year`` : Q x heures de fonctionnement, ou None.
        """
        # résultat périmé si une saisie a changé depuis calculate() (VB131)
        if self.Q is None or self._saisies() != getattr(self, '_saisies_calculees', None):
            self.calculate()
        temperatures = list(self.df['Température sortie (°C)'])
        self.heat_loss_kW = self.Q / 1000.0
        self.U_W_m2K = 1.0 / self.R_total
        self.T_surface_ext_C = temperatures[0]
        self.T_surface_int_C = temperatures[-2] if len(temperatures) > 1 else temperatures[0]
        self.hours_per_year = hours_per_year
        self.heat_loss_MWh_per_year = (None if not hours_per_year
                                       else self.heat_loss_kW * hours_per_year / 1000.0)
        return {k: getattr(self, k) for k in (
            'heat_loss_kW', 'U_W_m2K', 'T_surface_ext_C', 'T_surface_int_C',
            'heat_loss_MWh_per_year')}
