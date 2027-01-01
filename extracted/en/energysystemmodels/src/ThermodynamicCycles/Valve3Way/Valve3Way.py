"""Valve3Way -- vanne 3 voies de reglage (melange / repartition), loi Kv.

VALIDATION
----------
Loi Kv de dimensionnement (``recommended_kvs``, ``_dp_valve_open_bar``) :
ASHRAE Handbook HVAC Systems and Equipment (SI) 2024, ch. 46 Valves,
eq. (1) p. 46.10 (Kv = Q (SG / 0,01 p)^0,5, p en kPa : 0,01 p est donc des bar)
et exemples chiffres eq. (2) p. 46.10, (3) et (4) p. 46.11 :

    Q 2,27 m3/h, 6,9 kPa  -> Kv publie 8,63  ; classe 8,642 (+0,14 %)
    Q 2,27 m3/h, 27,6 kPa -> Kv publie 4,3   ; classe 4,321 (+0,49 %)
    Q 0,68 m3/h, 34,5 kPa -> Kv publie 1,16  ; classe 1,158 (-0,20 %)

Ecarts : arrondis de l'ouvrage (racines a 3 chiffres : 0,263, 0,525, 0,587).
Rejoue avec l'autorite cible 0,5 (DP_vanne = DP_branche). Sens inverse :
Kv 8,63 a 2,27 m3/h -> 6,919 kPa. Test :
test/ThermodynamicCycles/test_valve3way_ashrae_kv.py ; scene PyqtSimulator
« Vanne 3 voies, Kv (ASHRAE HVAC 2024 ch. 46) ».

NON VALIDE sur valeur publiee : la definition de l'autorite
(a = DP_vanne / (DP_vanne + DP_branche), meme page p. 46.9, plage 0,25-0,5
recommandee) est reprise sans exemple chiffre ; la caracteristique installee,
le melange thermique et la table DN_KVS (ordres de grandeur catalogue) ne le
sont pas non plus.
"""
import logging
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Mixer.Mixer import mixing_enthalpy
import CoolProp.CoolProp as CP
import math
from ThermodynamicCycles.results_frame import build_df, with_timestamp

class Object:
    MIN_VALID_PRESSURE_PA = 1.0e5

    # Table DN -> Kvs [m3/h] de la VOIE DIRECTE (partie droite) d'une vanne 3V
    # de reglage. Loi appliquee sur cette voie : Qv = Kvs * sqrt(DPv / densite).
    DN_KVS = {
        "DN08": 0.6, "DN10": 1.5, "DN15": 3.0, "DN20": 5.0, "DN25": 8.0,
        "DN32": 12.0, "DN40": 20.0, "DN50": 30.0, "DN65": 50.0, "DN80": 80.0,
        "DN100": 130.0,
        # Grands départs de sous-station (vanne à brides PN16) : ordres de
        # grandeur catalogue (ex. Siemens VXF : DN125 Kvs 250, DN150 Kvs 315)
        # ramenés sur la progression de la table (~x1,5 par DN).
        "DN125": 200.0, "DN150": 300.0,
    }

    @classmethod
    def kvs_from_dn(cls, dn):
        """DN (ex. 'DN50', 'dn 50', '50') -> Kvs voie directe [m3/h] ou None."""
        if dn is None:
            return None
        key = str(dn).strip().upper().replace(" ", "")
        if key in ("", "-", "—", "NONE"):
            return None
        digits = key[2:] if key.startswith("DN") else key
        if digits.isdigit():
            key = "DN" + digits.zfill(2)
        return cls.DN_KVS.get(key)

    INTERFACE = {'titre': 'Vanne 3 voies (mélange)', 'entrees': ['Inlet1', 'Inlet2'], 'sorties': ['Outlet'], 'parametres': [{'k': 'DN', 'l': 'Diamètre nominal (ex. DN50)', 'u': '', 'defaut': None}, {'k': 'Kvs', 'l': 'Kvs voie directe (repli si DN absent)', 'u': 'm³/h', 'defaut': 8.0}, {'k': 'alpha', 'l': 'Ratio de mélange (0-1)', 'u': '', 'defaut': 0.5}, {'k': 'T_target', 'l': 'Température cible', 'u': '°C', 'defaut': 60}, {'k': 'rangeability', 'l': 'Rangeabilité', 'u': '', 'defaut': 50.0}, {'k': 'F_max', 'l': 'Débit maximum', 'u': 'kg/s', 'defaut': 10.0}, {'k': 'F_min', 'l': 'Débit minimum', 'u': 'kg/s', 'defaut': 0.1}, {'k': 'F_secondary', 'l': 'Débit secondaire total imposé', 'u': 'kg/s', 'defaut': None}], 'choix': [{'k': 'valve_characteristic', 'l': 'Caractéristique de vanne', 'options': ['linear', 'equal_percentage'], 'defaut': 'linear'}, {'k': 'interp_mode', 'l': 'Interpolation de la table fabricant', 'options': ['linear', 'log'], 'defaut': 'linear'}], 'resultats': [{'k': 'delta_P', 'l': 'Perte de charge de la vanne', 'u': 'Pa'}, {'k': 'delta_P_in1', 'l': 'Perte de charge voie 1', 'u': 'Pa'}, {'k': 'delta_P_in2', 'l': 'Perte de charge voie 2', 'u': 'Pa'}, {'k': 'opening', 'l': 'Ouverture effective', 'u': '%'}, {'k': 'authority', 'l': 'Autorité de vanne', 'u': ''}, {'k': 'design_flow_violation', 'l': 'Débit hors plage de design', 'u': ''}]}

    def __init__(self, mode="mixing"):
        # Ports fluide selon le mode
        self.Timestamp = None
        if mode == "mixing":
            self.Inlet1 = FluidPort(fluid='Water')  # Entrée principale
            self.Inlet2 = FluidPort(fluid='Water')  # Entrée secondaire
            self.Outlet = FluidPort(fluid='Water')  # Sortie mélange
        else:  # mode "diverting"
            self.Inlet = FluidPort(fluid='Water')   # Entrée
            self.Outlet1 = FluidPort(fluid='Water') # Sortie principale
            self.Outlet2 = FluidPort(fluid='Water') # Sortie bypass
        
        # Port retour commun aux deux modes
        self.Return_Port = FluidPort(fluid='Water')
        
        # Paramètres de design de la vanne
        self.F_max = 10.0  # Débit maximum [kg/s]
        self.F_min = 0.1   # Débit minimum [kg/s]

        # -------------------------------------------------------------------
        # DIMENSIONNEMENT : LE Kv/Kvs N'EST PAS UN PARAMETRE UTILISATEUR.
        # L'utilisateur choisit un DN (et, plus tard, un type/produit de vanne) ;
        # le Kvs est DEDUIT par resolve_kvs() -> table DN_KVS (ou base produits).
        # -------------------------------------------------------------------
        # DN de la vanne = ENTREE de dimensionnement (ex. 'DN50'). None => on
        # retombe sur le repli Kvs ci-dessous (le node impose toujours un DN).
        self.DN = None
        # Type / reference produit (pour une future base de donnees DN+type ->
        # Kvs). None => table DN generique.
        self.valve_type = None
        # Kvs VOIE DIRECTE [m3/h @ 1 bar] : valeur DERIVEE (resolve_kvs) du DN,
        # NE PAS renseigner cote utilisateur. Repli si DN non defini/inconnu.
        self.Kvs = 8.0
        # Voie PERPENDICULAIRE (bypass) : Kvs derive = ratio * Kvs voie directe
        # (une vraie base produits fournira la valeur exacte). Kvs_bypass permet
        # un forçage absolu interne (avance), None => ratio * Kvs.
        self.bypass_kvs_ratio = 1.0
        self.Kvs_bypass = None
        # Caracteristique de vanne (defaut robuste sans solveur reseau: linear).
        # equal_percentage reste disponible et configurable.
        self.valve_characteristic = "linear"
        self.rangeability = 50.0
        # Table de caracteristique intrinseque phi(x)=Kv/Kvs (course x in [0,1]),
        # pour brancher une courbe fabricant/litterature interpolee. None => on
        # utilise la loi analytique valve_characteristic. Chargee via
        # set_characteristic_table() (normalisee a phi(1)=1).
        self.characteristic_table = None
        # Mode d'interpolation d'une table fabricant : 'linear' (defaut, comme la
        # TA) ou 'log' (semi-log, correct pour les courbes equipourcentage ou
        # log(Kv) est lineaire en x).
        self.interp_mode = "linear"
        # Sens de propagation de la pression :
        #   'auto' (defaut) : si la pression du PORT DE SORTIE est connue -> on
        #       REMONTE la pression d'entree (P_in = P_out + dP, aval->amont, comme
        #       TA_Valve.calculate_inverse) ; sinon repli forward (P_out = P_in-dP).
        #   'forward' : toujours P_out = P_in - dP.
        #   'upstream': forcer aval->amont (necessite P_out connue).
        self.pressure_propagation = "auto"
        
        # Mode de fonctionnement et paramètres
        self.mode = mode
        self.alpha = 0.5   # Ratio de mélange/répartition (0-1)
        #: gain local dT_sortie/dalpha (K par unite d'ouverture), melange seulement
        self.gain_T_per_opening = None
        self.opening = 0   # Taux d'ouverture effectif (0-100%)
        self.T_measured = None
        
        # Résultats
        self.df = None
        self.last_warning = ""
        self.design_flow_violation = False
        self.dp_in1_bar = 0.0
        self.dp_in2_bar = 0.0
        self.dp_valve_bar = 0.0
        # Pertes de charge en Pa, appellation commune a tous les modeles
        # hydrauliques (delta_P) ; les attributs *_bar sont conserves pour
        # compatibilite (2026-09-24).
        self.delta_P = 0.0          # perte de la vanne = max des deux voies (Pa)
        self.delta_P_in1 = 0.0      # voie 1 (Pa)
        self.delta_P_in2 = 0.0      # voie 2 (Pa)
        self.dp_straight_bar = 0.0  # voie directe (partie droite)
        self.dp_perp_bar = 0.0      # voie perpendiculaire (bypass/melange)
        self.f1_cmd = 0.0
        self.f2_cmd = 0.0
        # Mixing policy pour usage thermique:
        # - Inlet1 (en face de la sortie) = branche reseau au debit impose
        # - Inlet2 (perpendiculaire)      = debit calcule (info debit amont ignoree)
        self.network_inlet = "inlet1"
        
        # Ajout des paramètres de régulation
        self.T_target = 60  # Température cible [°C]
        self.control_mode = "temperature"  # "temperature" ou "flow"
        # MELANGE : debit TOTAL secondaire [kg/s] impose par la pompe AVAL (apres
        # la vanne). None => repli sur Outlet.F impose puis Inlet1.F. C'est le
        # debit CONSTANT que la vanne repartit entre ses deux voies (jumeau
        # numerique d'une vraie vanne melangeuse a pompe secondaire).
        self.F_secondary = None
        # Port retour echangeur -- DECLARE MAIS INUTILISE (audit item 16, 2026-12-01) :
        # calculate() ne le lit ni ne l'ecrit ; il est conserve pour ne pas
        # casser l'API publique. Ne pas le brancher en croyant qu'il calcule.
        self.Return_Port = FluidPort(fluid='Water')

        # -------------------------------------------------------------------
        # DIMENSIONNEMENT HYDRAULIQUE / AUTORITE DE VANNE (additif, non intrusif)
        # -------------------------------------------------------------------
        # Montage hydraulique de la vanne 3 voies. Il fixe QUELLE branche voit
        # son debit varier (branche "variable" / voie de reglage fermee) :
        #   - "repartition"/"decharge" (diverting/bypass) : debit pompe constant,
        #        debit recepteur variable  -> branche variable = circuit recepteur
        #        Critere : DP_vanne(voie directe, DPst) = DPls + DPa
        #   - "melange" (mixing) : debit secondaire ~constant, debit primaire
        #        variable -> branche variable = ligne primaire
        #        Critere : DP_vanne ~= DPlp = DPe
        #   - "injection" : branche variable = branche d'injection primaire
        #        Critere : DP_vanne ~= DP_injection
        self.mounting = "melange"
        # Perte de charge [bar] de la branche a debit VARIABLE (voie de reglage
        # fermee) au debit de design : DPls+DPa (decharge), DPlp=DPe (melange),
        # DP_injection (injection). Requis pour l'autorite.
        self.dp_control_branch_bar = None
        # Debit de design [kg/s] pour le calcul d'autorite (defaut : F_max).
        self.design_flow_kg_s = None
        # Masse volumique de design [kg/m3] si aucun port n'est renseigne.
        self.design_rho = 1000.0
        # Autorite visee et plage acceptable (usage HVAC courant).
        self.authority_target = 0.5
        self.authority_min = 0.3
        self.authority_max = 0.7
        # Resultats de dimensionnement
        self.authority = None
        self.sizing = None

        # --- Callback backend (regle des modeles hydrauliques : TA_Valve,
        # StraightPipe) : quand l'AVAL impose la pression du PORT DE SORTIE
        # PRINCIPAL (voie directe), la vanne remonte la pression d'entree
        # (calculate() auto-inverse, cf. pressure_propagation). Deferre/iteratif
        # si un ordonnanceur de propagation est actif, sinon synchrone. ---
        self._propagating = False
        if self.mode == "mixing":
            self.Outlet.callback = self.on_pressure_change
        else:  # diverting : sortie principale = Outlet1 (voie directe)
            self.Outlet1.callback = self.on_pressure_change

    def on_pressure_change(self):
        """Callback : la pression du port de sortie principal a change (imposee
        en aval) -> recalcul ; calculate() propage AVAL->AMONT (P_in=P_out+dP).
        Garde de re-entrance (le composant ne se recalcule pas recursivement)."""
        if self._propagating:
            return
        self._propagating = True
        try:
            self.calculate()
        except Exception:
            logging.getLogger(__name__).debug("Erreur contournée : vanne : recalcul après changement de pression impossible", exc_info=True)
        finally:
            self._propagating = False

    @staticmethod
    def _set_p_silent(port, value):
        """Fixe port.P SANS declencher son callback (evite un inverse parasite en
        mode forward, comme TA_Valve qui desactive son callback pendant l'ecriture)."""
        if port is None:
            return
        cb = getattr(port, "callback", None)
        port.callback = None
        try:
            port.P = value
        finally:
            port.callback = cb

    # -----------------------------------------------------------------------
    # Helpers dimensionnement / autorite
    # -----------------------------------------------------------------------
    def _all_ports(self):
        names = ("Inlet1", "Inlet2", "Outlet", "Inlet", "Outlet1", "Outlet2",
                 "Return_Port")
        return [getattr(self, n) for n in names if getattr(self, n, None) is not None]

    def _design_rho(self):
        """rho de design [kg/m3] : priorite a un port renseigne, sinon design_rho."""
        for p in self._all_ports():
            try:
                rho = getattr(p, "rho", None)
                if rho and float(rho) > 0:
                    return float(rho)
            except Exception:
                continue
        try:
            rho = float(getattr(self, "design_rho", 1000.0) or 1000.0)
            return rho if rho > 0 else 1000.0
        except Exception:
            return 1000.0

    def _design_flow(self):
        f = self.design_flow_kg_s
        if f is None:
            f = self.F_max
        return max(0.0, self._safe_float(f, 0.0))

    def _sync_delta_P_pa(self):
        """Recopie en Pa les pertes calculees en bar (1 bar = 1e5 Pa)."""
        self.delta_P_in1 = self.dp_in1_bar * 1e5
        self.delta_P_in2 = self.dp_in2_bar * 1e5
        self.delta_P = self.dp_valve_bar * 1e5

    def _dp_valve_open_bar(self, flow_kg_s=None, kvs=None):
        """Perte de charge [bar] de la vanne GRANDE OUVERTE (voie de reglage),
        au debit de design, via la loi Kv : DP = (Q/Kvs)^2 * rho_rel.
        C'est le DPst (voie directe) du montage decharge et le DP_vanne des
        montages melange/injection.
        """
        if kvs is None:
            self.apply_dn()  # Kvs voie directe (partie droite) prerègle par le DN
        flow = self._design_flow() if flow_kg_s is None else max(0.0, self._safe_float(flow_kg_s, 0.0))
        rho = self._design_rho()
        rho_rel = rho / 1000.0
        q_m3h = (flow / rho) * 3600.0
        kv = max(1e-9, self._safe_float(kvs if kvs is not None else self.Kvs, self.Kvs))
        return ((q_m3h / kv) ** 2) * rho_rel

    @staticmethod
    def _mounting_family(mounting):
        m = str(mounting or "melange").strip().lower()
        if m in ("repartition", "répartition", "decharge", "décharge", "diverting", "bypass"):
            return "repartition"
        if m in ("injection",):
            return "injection"
        return "melange"

    def _mounting_criterion(self, family):
        return {
            "repartition": "DP_vanne(voie directe, DPst) = DPls + DPa",
            "melange": "DP_vanne ~= DPlp = DPe",
            "injection": "DP_vanne ~= DP_injection",
        }.get(family, "DP_vanne ~= Dp_branche_variable")

    def compute_authority(self, dp_control_branch_bar=None):
        """Autorite a = DP_V100 / (DP_V100 + DP_branche_variable).

        DP_V100 = perte de charge de la vanne grande ouverte (voie de reglage) au
        debit de design. DP_branche_variable = dp_control_branch_bar (branche dont
        le debit varie quand la vanne module).
        Renvoie None si la Dp de la branche variable n'est pas fournie.
        """
        dpc = dp_control_branch_bar if dp_control_branch_bar is not None else self.dp_control_branch_bar
        if dpc is None:
            self.authority = None
            self.last_warning = ("Autorite indisponible : dp_control_branch_bar "
                                 "(Dp branche variable) non renseignee.")
            return None
        dpc = max(0.0, float(dpc))
        dpv = self._dp_valve_open_bar()
        denom = dpv + dpc
        if denom <= 0:
            self.authority = None
            return None
        a = dpv / denom
        self.authority = a
        return a

    def recommended_kvs(self, dp_control_branch_bar=None, authority_target=None):
        """Kvs recommande pour atteindre l'autorite visee.

        a = DP_V100 / (DP_V100 + DPc)  =>  DP_V100_cible = DPc * a / (1 - a).
        Puis Kvs = Q_design / sqrt(DP_V100_cible / rho_rel).
        Pour a=0.5 : DP_V100_cible = DPc (critere DP_vanne = DP_branche_variable).
        """
        dpc = dp_control_branch_bar if dp_control_branch_bar is not None else self.dp_control_branch_bar
        if dpc is None:
            return None
        dpc = max(1e-12, float(dpc))
        a_t = self._safe_float(authority_target if authority_target is not None else self.authority_target, 0.5)
        a_t = min(0.95, max(0.05, a_t))
        dpv_target = dpc * a_t / (1.0 - a_t)
        rho = self._design_rho()
        rho_rel = rho / 1000.0
        q_m3h = (self._design_flow() / rho) * 3600.0
        if dpv_target <= 0:
            return None
        return q_m3h / math.sqrt(dpv_target / rho_rel)

    def recommended_dn(self, dp_control_branch_bar=None, authority_target=None):
        """DN recommande pour l'autorite visee (l'utilisateur raisonne en DN,
        pas en Kvs). = le DN de DN_KVS dont le Kvs est le plus proche du Kvs
        recommande (recommended_kvs). Renvoie (DN, Kvs_table) ou None.
        """
        reco_kv = self.recommended_kvs(dp_control_branch_bar, authority_target)
        if reco_kv is None or reco_kv <= 0:
            return None
        best = min(self.DN_KVS.items(), key=lambda it: abs(it[1] - reco_kv))
        return best  # (nom_DN, Kvs_de_ce_DN)

    def installed_characteristic(self, opening_ratio, authority=None):
        """Caracteristique INSTALLEE Q/Qmax en fonction de la commande x.

        La courbe intrinseque (self.valve_characteristic) est distordue par
        l'autorite lorsque la vanne est en serie avec une resistance fixe :
            Q/Qmax = phi(x) / sqrt(a + (1-a) * phi(x)^2)
        avec phi(x) = Kv(x)/Kvs. a->1 : courbe intrinseque conservee ;
        a faible : distorsion vers "tout-ou-rien" (regulation degradee).
        """
        a = self.authority if authority is None else authority
        if a is None:
            a = self._safe_float(self.authority_target, 0.5)
        a = min(1.0, max(1e-6, float(a)))
        phi = self._kv_from_opening(opening_ratio) / max(1e-9, float(self.Kvs))
        phi = max(0.0, phi)
        return phi / math.sqrt(a + (1.0 - a) * phi * phi)

    def check_sizing(self, dp_control_branch_bar=None):
        """Verifie le bon dimensionnement de la vanne selon le montage.

        Principe unificateur : la vanne est bien choisie quand sa perte de charge
        grande ouverte (voie de reglage) est du meme ordre que la Dp de la branche
        a debit variable, soit une autorite a ~= 0.5 (acceptable 0.3-0.7).
          - repartition/decharge : DP_vanne(voie directe, DPst) = DPls + DPa
          - melange              : DP_vanne ~= DPlp = DPe
          - injection            : DP_vanne ~= DP_injection

        ``verdict`` qualifie la VANNE : autorite trop faible = vanne trop grande
        = « surdimensionnee » (etiquettes permutees jusqu'au 23/12/2026, VB49).

        Renvoie (et stocke dans self.sizing) un dict :
          {mounting, criterion, dp_valve_open_bar, dp_control_branch_bar,
           authority, verdict, ok, recommended_Kvs, message}
        """
        family = self._mounting_family(self.mounting)
        criterion = self._mounting_criterion(family)
        dpc = dp_control_branch_bar if dp_control_branch_bar is not None else self.dp_control_branch_bar
        dpv = self._dp_valve_open_bar()

        result = {
            "mounting": family,
            "criterion": criterion,
            "dp_valve_open_bar": dpv,
            "dp_control_branch_bar": None if dpc is None else max(0.0, float(dpc)),
            "authority": None,
            "verdict": None,
            "ok": False,
            "DN": self.DN,
            "Kvs": self._safe_float(self.Kvs, None),
            "recommended_Kvs": None,
            "recommended_DN": None,
            "message": "",
        }

        if dpc is None:
            result["verdict"] = "indetermine"
            result["message"] = ("Dp de la branche variable (dp_control_branch_bar) "
                                 "non renseignee : autorite non calculable. "
                                 f"Critere attendu : {criterion}.")
            self.sizing = result
            self.authority = None
            return result

        a = self.compute_authority(dpc)
        reco = self.recommended_kvs(dpc)
        reco_dn = self.recommended_dn(dpc)
        result["authority"] = a
        result["recommended_Kvs"] = reco
        result["recommended_DN"] = reco_dn[0] if reco_dn else None

        a_min = self._safe_float(self.authority_min, 0.3)
        a_max = self._safe_float(self.authority_max, 0.7)
        if a is None:
            result["verdict"] = "indetermine"
            result["message"] = "Autorite non calculable."
        elif a < a_min:
            result["verdict"] = "surdimensionnee"
            result["ok"] = False
            dn_txt = f" -> choisir un DN plus PETIT (~{result['recommended_DN']})" if result["recommended_DN"] else ""
            result["message"] = (
                f"Autorite a={a:.2f} < {a_min:.2f} : vanne trop grande (DN/Kvs trop eleve). "
                f"La vanne module sur une trop faible part de la Dp -> regulation "
                f"instable/quasi tout-ou-rien{dn_txt} "
                f"(Kvs cible ~{reco:.2f}, a={self.authority_target:.2f}). Critere : {criterion}."
            )
        elif a > a_max:
            result["verdict"] = "sous-dimensionnee"
            result["ok"] = False
            dn_txt = f" -> choisir un DN plus GRAND (~{result['recommended_DN']})" if result["recommended_DN"] else ""
            result["message"] = (
                f"Autorite a={a:.2f} > {a_max:.2f} : vanne trop petite (DN/Kvs trop faible). "
                f"Perte de charge et consommation de pompage excessives{dn_txt} "
                f"(Kvs cible ~{reco:.2f}, a={self.authority_target:.2f}). Critere : {criterion}."
            )
        else:
            result["verdict"] = "correcte"
            result["ok"] = True
            result["message"] = (
                f"Autorite a={a:.2f} dans [{a_min:.2f}, {a_max:.2f}] : vanne correctement "
                f"choisie. {criterion} (DP_vanne={dpv:.3f} bar ~ DP_branche="
                f"{float(dpc):.3f} bar)."
            )

        self.sizing = result
        return result

    @staticmethod
    def _clamp01(value):
        return max(0.0, min(1.0, float(value)))

    @staticmethod
    def _safe_flow(value):
        try:
            if value is None:
                return 0.0
            return max(0.0, float(value))
        except (TypeError, ValueError):
            return 0.0

    def _safe_temp_degC(self, port):
        """Renvoie la température d'un port en °C, ou None si indisponible.

        Le port peut arriver sans T explicite (P/h seulement) ; on tente alors
        un recalcul des propriétés.
        """
        if port is None:
            return None
        try:
            if port.T is None:
                port.calculate_properties()
            if port.T is None:
                return None
            return float(port.T) - 273.15
        except Exception:
            return None

    @staticmethod
    def _safe_float(value, default):
        try:
            return float(value)
        except (TypeError, ValueError):
            return float(default)

    def _update_design_flow_flag(self, total_flow):
        self.design_flow_violation = False
        self.last_warning = ""
        try:
            fmin = float(self.F_min)
            fmax = float(self.F_max)
            if total_flow < fmin or total_flow > fmax:
                self.design_flow_violation = True
                self.last_warning = (
                    f"Débit hors plage design [{fmin:.3f}, {fmax:.3f}] kg/s : "
                    f"{total_flow:.3f} kg/s"
                )
        except Exception:
            logging.getLogger(__name__).info("Erreur contournée : vanne : plage de débit de design non contrôlée", exc_info=True)

    @staticmethod
    def _rho_rel(port):
        """Densite relative (a l'eau) pour la loi Kv: rho_rel = rho/1000."""
        try:
            rho = float(getattr(port, "rho", None) or 1000.0)
            if rho <= 0:
                rho = 1000.0
            return rho / 1000.0
        except Exception:
            return 1.0

    @staticmethod
    def _flow_m3h(port, flow_kg_s):
        """Convertit un debit massique [kg/s] en debit volumique [m3/h]."""
        try:
            rho = float(getattr(port, "rho", None) or 1000.0)
            if rho <= 0:
                rho = 1000.0
            return (float(flow_kg_s) / rho) * 3600.0
        except Exception:
            return 0.0

    def _kv_from_opening(self, opening_ratio, kvs=None):
        """Loi de vanne pour la regulation.

        - equal_percentage (par defaut, courant en HVAC):
          Kv = Kvs * R^(x-1), x in [0,1], R=rangeability.
        - linear:
          Kv = Kvs * x

        `kvs` permet d'imposer le Kvs de la voie consideree (ex.: Kvs de la voie
        DIRECTE issu du DN pour la partie droite, Kvs_bypass pour la voie
        perpendiculaire). Par defaut : self.Kvs (voie directe).

        Priorite de la caracteristique (comment Kv varie avec l'ouverture) :
          1. characteristic_table fournie -> Kv = Kvs * phi(x) par INTERPOLATION de
             la courbe fabricant/litterature. Mode self.interp_mode :
               'linear' (defaut, comme la vanne TA) ou 'log' (semi-log : correct
               pour les courbes exponentielles/equipourcentage ou log(Kv) est
               lineaire en x) ;
          2. sinon LOI ANALYTIQUE EXACTE selon valve_characteristic :
               - linear                       : Kv = Kvs * x
               - equal_percentage / logarithmic: Kv = Kvs * R^(x-1)  (log(Kv) lin.)
               - parabolic / quadratic        : Kv = Kvs * x^2
               - quick_opening                : Kv = Kvs * sqrt(x)
        Dans tous les cas Kv(1)=Kvs (Kvs = ouverture TOTALE, valeur du DN).

        NB : l'interpolation LINEAIRE n'est exacte que pour la caracteristique
        lineaire. Pour les autres formes CONNUES, on utilise la loi analytique
        (aucune erreur d'interpolation) ; l'interpolation n'est reservee qu'aux
        DONNEES tabulees, ou 'log' est recommande pour les vannes equipourcentage.
        On applique un plancher numerique pour eviter les divisions par zero.
        """
        kvs = max(1e-9, float(self.Kvs if kvs is None else kvs))
        x = max(0.0, min(1.0, float(opening_ratio)))

        # 1) Table de caracteristique interpolee (courbe fabricant), si fournie.
        table = getattr(self, "characteristic_table", None)
        if table:
            mode = str(getattr(self, "interp_mode", "linear") or "linear").strip().lower()
            phi = self._interp_xy(x, table, mode=mode)
            if phi is not None:
                return max(1e-6, kvs * max(0.0, float(phi)))

        # 2) Lois analytiques standard de la litterature (EXACTES, sans interp.).
        charac = str(getattr(self, "valve_characteristic", "linear") or "linear").strip().lower()
        if charac == "linear":
            kv = kvs * x
        elif charac in ("parabolic", "quadratic", "square"):
            kv = kvs * x * x
        elif charac in ("quick_opening", "quick-opening", "quick", "sqrt"):
            kv = kvs * (x ** 0.5)
        else:
            # equal_percentage / logarithmic (par defaut) : log(Kv) lineaire en x.
            try:
                r = max(1.01, float(getattr(self, "rangeability", 50.0) or 50.0))
            except Exception:
                r = 50.0
            kv = kvs * (r ** (x - 1.0))

        return max(1e-6, kv)

    @staticmethod
    def _interp_xy(x, points, mode="linear"):
        """Interpolation de points (x_i, y_i), avec clamp aux bornes.

        mode='linear' : interpolation lineaire y0 + t*(y1-y0) (exacte pour une
            caracteristique lineaire, standard pour tables fines - comme la TA).
        mode='log'    : interpolation SEMI-LOG (log(y) lineaire en x) - correcte
            pour les courbes exponentielles / equipourcentage. Repli lineaire si
            une ordonnee est <= 0.
        """
        try:
            pts = sorted((float(a), float(b)) for a, b in points)
        except (TypeError, ValueError):
            return None
        if not pts:
            return None
        if x <= pts[0][0]:
            return pts[0][1]
        if x >= pts[-1][0]:
            return pts[-1][1]
        use_log = str(mode).strip().lower() == "log"
        for i in range(1, len(pts)):
            x0, y0 = pts[i - 1]
            x1, y1 = pts[i]
            if x <= x1:
                if x1 == x0:
                    return y1
                t = (x - x0) / (x1 - x0)
                if use_log and y0 > 0.0 and y1 > 0.0:
                    return math.exp(math.log(y0) + t * (math.log(y1) - math.log(y0)))
                return y0 + t * (y1 - y0)
        return pts[-1][1]

    def set_characteristic_table(self, spec, n=21, rangeability=None):
        """Charge une caracteristique intrinseque tabulee phi(x)=Kv/Kvs, NORMALISEE
        a phi(1)=1 (Kvs = ouverture totale = valeur du DN).

        `spec` :
          - liste de points (x, y) : x = course relative [0,1], y = Kv/Kvs OU Kv
            absolu (fabricant). Normalisee par sa valeur a pleine ouverture.
          - nom standard de la litterature : 'linear', 'equal_percentage'
            (R = rangeability), 'quick_opening' (~sqrt(x)), 'parabolic' (x^2).
        Renvoie la table normalisee (et la stocke dans self.characteristic_table).
        Mettre spec=None pour revenir aux lois analytiques.
        """
        if spec is None:
            self.characteristic_table = None
            return None

        if isinstance(spec, (list, tuple)) and spec and not isinstance(spec, str):
            pts = sorted((float(a), float(b)) for a, b in spec)
        else:
            name = str(spec).strip().lower().replace("-", "_")
            r = max(1.01, float(rangeability if rangeability is not None else (self.rangeability or 50.0)))
            xs = [i / (n - 1) for i in range(n)]
            if name in ("equal_percentage", "eqm", "percentage", "%"):
                pts = [(x, r ** (x - 1.0)) for x in xs]
            elif name in ("quick_opening", "quick", "tor"):
                pts = [(x, x ** 0.5) for x in xs]
            elif name in ("parabolic", "square"):
                pts = [(x, x * x) for x in xs]
            else:  # linear
                pts = [(x, x) for x in xs]

        # Normalisation phi(1)=1 par la valeur a pleine ouverture (max en x).
        top = pts[-1][1] if pts[-1][1] else max((y for _, y in pts), default=1.0)
        top = top or 1.0
        self.characteristic_table = [(x, y / top) for x, y in pts]
        return self.characteristic_table

    # -------------------------------------------------------------------
    # Courbes de caracteristique "fabricant" (bibliotheque + chargement de
    # points datasheet reels), avec mode d'interpolation approprie.
    # -------------------------------------------------------------------
    # Caracteristiques inherentes STANDARD (IEC 60534) que les fabricants de
    # vannes de reglage specifient. (law, rangeability, interp_mode conseille).
    # equipourcentage -> interpolation 'log' (log(Kv) lineaire en x) ; les autres
    # sont de toute facon calculees exactement par leur loi analytique.
    CHARACTERISTIC_LIBRARY = {
        "lineaire":             ("linear", None, "linear"),
        "equal_percentage_25":  ("equal_percentage", 25.0, "log"),
        "equal_percentage_50":  ("equal_percentage", 50.0, "log"),
        "equal_percentage_100": ("equal_percentage", 100.0, "log"),
        "quick_opening":        ("quick_opening", None, "linear"),
        "parabolique":          ("parabolic", None, "linear"),
    }

    @classmethod
    def characteristic_library_names(cls):
        return list(cls.CHARACTERISTIC_LIBRARY.keys())

    def load_characteristic_preset(self, name, n=41):
        """Charge une caracteristique STANDARD de la bibliotheque comme table
        interpolable (course->Kv/Kvs), avec le mode d'interpolation conseille.

        Genere a partir de la loi IEC (equipourcentage R^(x-1), lineaire, etc.)
        avec la rangeability du preset -> table EXACTE (echantillon fin). Pour la
        famille equipourcentage, interp_mode='log' rend l'interpolation exacte
        meme avec peu de points. Renvoie la table (ou None si nom inconnu).
        """
        entry = self.CHARACTERISTIC_LIBRARY.get(str(name).strip().lower())
        if entry is None:
            return None
        law, r, interp = entry
        if r:
            self.rangeability = r
        self.interp_mode = interp
        self.valve_characteristic = law
        return self.set_characteristic_table(law, n=n, rangeability=r)

    def load_characteristic_curve(self, points, interp_mode="log", normalize=True):
        """Branche une COURBE FABRICANT REELLE (datasheet) : liste de points
        (course relative x in [0,1], Kv). C'est le crochet pour des donnees
        mesurees/publiees qui ne suivent pas une loi analytique propre.

        - normalize=True : normalise a phi(1)=1 (Kvs = ouverture totale = DN),
          donc les points peuvent etre en Kv ABSOLU ou en Kv/Kvs ;
        - interp_mode : 'log' recommande (Kv de vanne = quasi log-lineaire) ou
          'linear'.
        Renvoie la table normalisee (stockee dans characteristic_table), ou None.
        """
        if not points:
            self.characteristic_table = None
            return None
        self.interp_mode = str(interp_mode or "log").strip().lower()
        if normalize:
            return self.set_characteristic_table(list(points))
        self.characteristic_table = sorted((float(a), float(b)) for a, b in points)
        return self.characteristic_table

    def _delta_p_bar_kv(self, port, flow_kg_s, kv_eff):
        """Calcule la perte de charge [bar] avec la relation Kv standard:
        Q(m3/h) = Kv * sqrt(DeltaP(bar) / rho_rel)
        => DeltaP(bar) = (Q/Kv)^2 * rho_rel
        """
        q_m3h = self._flow_m3h(port, flow_kg_s)
        rho_rel = self._rho_rel(port)
        return ((q_m3h / max(kv_eff, 1e-9)) ** 2) * rho_rel

    def _use_upstream_pressure(self, outlet_port):
        """Doit-on propager la pression AVAL->AMONT (P_in = P_out + dP) ?

        'auto' (defaut) : oui SI la pression du port de sortie est connue ;
        'upstream' : oui (si P_out connue) ; 'forward' : jamais.
        """
        pp = str(getattr(self, "pressure_propagation", "auto") or "auto").strip().lower()
        if pp == "forward":
            return False
        known = outlet_port is not None and getattr(outlet_port, "P", None) is not None
        if pp == "upstream":
            return known
        return known  # auto

    def resolve_kvs(self):
        """Deduit le Kvs de la VOIE DIRECTE depuis la selection utilisateur.

        Le Kv/Kvs n'est JAMAIS saisi par l'utilisateur : il decoule du DN (et,
        plus tard, du couple DN + type/produit via une base de donnees). Ordre :
          1. base produits (DN, valve_type)   [extension future, non encore fournie] ;
          2. table generique DN_KVS[DN].
        Si le DN n'est pas resolu, on conserve le Kvs de repli courant.
        Renvoie le Kvs applique (ou None si non resolu).
        """
        kv = None
        # 1) Hook base de donnees produits (DN + type de vanne) — a brancher quand
        #    une base sera fournie. Placeholder inerte pour l'instant.
        db = getattr(self, "PRODUCT_DB", None)
        if db and self.valve_type:
            try:
                kv = db.get((str(self.valve_type), str(self.DN)))
            except Exception:
                kv = None
        # 2) Repli : table DN generique.
        if kv is None:
            kv = self.kvs_from_dn(self.DN)
        if kv is not None:
            self.Kvs = float(kv)
        return kv

    # Retro-compat : apply_dn() reste un alias de resolve_kvs().
    def apply_dn(self):
        return self.resolve_kvs()

    def _kvs_bypass(self):
        """Kvs DERIVE de la voie perpendiculaire (bypass).

        Priorite : forçage absolu interne Kvs_bypass (avance) ; sinon
        bypass_kvs_ratio * Kvs voie directe (defaut ratio=1.0). Une base produits
        fournira plus tard le Kvs de bypass exact.
        """
        try:
            kb = self.Kvs_bypass
            if kb is not None and float(kb) > 0:
                return float(kb)
        except (TypeError, ValueError):
            pass
        try:
            ratio = float(getattr(self, "bypass_kvs_ratio", 1.0) or 1.0)
        except (TypeError, ValueError):
            ratio = 1.0
        return max(1e-9, ratio * float(self.Kvs))

    def calculate(self):
        """Calcul selon le mode de fonctionnement avec régulation."""
        # Prise en compte du DN (voie directe) avant tout calcul de perte de charge.
        self.apply_dn()
        # Pendant NOTRE calcul, on desactive le callback du port de sortie
        # principal : les ecritures F/P de ce port sont NOS sorties (pas des
        # impositions aval), elles ne doivent pas re-declencher la propagation.
        # Seules les ecritures EXTERNES (aval), hors calculate(), la declenchent.
        main_out = self.Outlet if self.mode == "mixing" else self.Outlet1
        cb = getattr(main_out, "callback", None)
        if main_out is not None:
            main_out.callback = None
        try:
            # RÉGULATION RETIRÉE : la vanne est un ACTIONNEUR pur. L'ouverture
            # (self.alpha, ratio 0-1) est une COMMANDE — soit manuelle (valeur
            # saisie), soit imposée par un SIGNAL externe (ex. PID). Aucun recalcul
            # interne d'alpha à partir d'une consigne de température : un régulateur
            # externe fournit le signal d'ouverture à la vanne.
            self.alpha = self._clamp01(self.alpha)
            if self.mode == "mixing":
                self._calculate_mixing()
            else:
                self._calculate_diverting()
        finally:
            if main_out is not None:
                main_out.callback = cb
        self._build_df()

    def _build_df(self):
        """Tableau de resultats a la convention du depot (``df`` + ``Timestamp``).

        La vanne n'en publiait AUCUN : `self.df` restait a `None` apres calcul,
        alors que tous les autres modeles du depot en rendent un. Les ports
        changent de nom selon le mode -- Inlet1/Inlet2/Outlet en melange,
        Inlet/Outlet1/Outlet2 en repartition -- et le tableau suit.
        """
        if self.mode == "mixing":
            ports = (("Inlet1", self.Inlet1), ("Inlet2", self.Inlet2),
                     ("Outlet", self.Outlet))
        else:
            ports = (("Inlet", self.Inlet), ("Outlet1", self.Outlet1),
                     ("Outlet2", self.Outlet2))

        lignes = {"mode": self.mode, "alpha (-)": self.alpha,
                  "Kvs (m3/h/bar^0.5)": self.Kvs}
        for nom, port in ports:
            lignes["%s.F (kg/s)" % nom] = getattr(port, "F", None)
            lignes["%s.P (Pa)" % nom] = getattr(port, "P", None)
            lignes["%s.h (J/kg)" % nom] = getattr(port, "h", None)
        lignes["delta_P_in1 (Pa)"] = self.delta_P_in1
        lignes["delta_P_in2 (Pa)"] = self.delta_P_in2
        lignes["delta_P (Pa)"] = self.delta_P
        lignes["debit hors plage"] = self.design_flow_violation
        lignes["avertissement"] = self.last_warning
        self.df = build_df(self, lignes, name="Valve3Way")
        return self.df
            
    # NOTE : les anciennes méthodes _regulate_mixing / _regulate_diverting
    # (régulation interne d'alpha sur consigne de température) ont été RETIRÉES.
    # La vanne est désormais un actionneur pur : l'ouverture (alpha) est une
    # commande manuelle ou fournie par un régulateur EXTERNE (signal PID).

    def _calculate(self):
        """Calcul selon le mode de fonctionnement."""
        if self.mode == "mixing":
            self._calculate_mixing()
        else:
            self._calculate_diverting()
    
    def _calculate_mixing(self):
        """Calcul mode mélange (2 entrées -> 1 sortie) — VANNE RÉELLE.

        Montage mélangeur avec pompe secondaire (aval) à débit ~constant : les
        deux voies débouchent sur le MÊME nœud de sortie (pression P_out commune),
        donc à débit total imposé Q_out (pompe) le débit se RÉPARTIT selon le
        ratio des Kv (hypothèse pressions d'entrée égales -> ΔP identique sur les
        deux voies) :
            Kv1 = Kvs·φ(α)         (voie directe A, s'ouvre avec α)
            Kv2 = Kvs·φ(1-α)       (voie bypass B, clapet complémentaire)
            Q1  = Q_out·Kv1/(Kv1+Kv2)   Q2 = Q_out·Kv2/(Kv1+Kv2)   (Q1+Q2 = Q_out)
            ΔP  = (Q_out/(Kv1+Kv2))² · ρ_rel   (BORNÉE, identique voies A et B)
        => Débit total CONSTANT ; ΔP bornée (constante pour des clapets linéaires,
        Kv1+Kv2 = Kvs). C'est le comportement d'une vraie vanne 3V mélangeuse
        (jumeau numérique) : en fermant, la vanne DÉCALE le mélange (température de
        sortie), elle ne fait NI exploser le débit total NI exploser la ΔP.
        """
        # Commande de vanne (alpha) bornee entre 0 et 1.
        self.alpha = self._clamp01(self.alpha)

        # Débit TOTAL (secondaire) imposé par la pompe AVAL. Priorité :
        #   1. F_secondary explicite (consigne de test / jumeau numérique) ;
        #   2. Outlet.F imposé (pompe après la vanne) — stable d'un calcul à
        #      l'autre car réécrit ci-dessous (pas de dérive au recalcul callback) ;
        #   3. repli Inlet1.F (débit réseau de référence, rétro-compat tests).
        q_out = None
        fs = getattr(self, "F_secondary", None)
        if fs is not None and self._safe_flow(fs) > 0:
            q_out = self._safe_flow(fs)
        if q_out is None:
            q_out = self._safe_flow(self.Outlet.F)
        if q_out <= 0:
            q_out = self._safe_flow(self.Inlet1.F)
        total_flow = max(0.0, q_out)
        self._update_design_flow_flag(total_flow)

        # Kv des deux voies (clapets complémentaires) selon la caractéristique :
        # - Inlet1 = VOIE DIRECTE (face sortie) -> Kvs direct (DN) ;
        # - Inlet2 = VOIE PERPENDICULAIRE (bypass) -> Kvs_bypass.
        kv1 = self._kv_from_opening(self.alpha, kvs=self.Kvs)
        kv2 = self._kv_from_opening(1.0 - self.alpha, kvs=self._kvs_bypass())
        ksum = kv1 + kv2
        if ksum <= 0:
            f1_cmd = total_flow
            f2_cmd = 0.0
        else:
            # Répartition à nœud aval commun (ΔP1 = ΔP2) -> Q_i ∝ Kv_i.
            f1_cmd = total_flow * kv1 / ksum
            f2_cmd = total_flow * kv2 / ksum

        # Débits de branche calculés (les ports d'entrée portent le débit réparti).
        self.Inlet1.F = f1_cmd
        self.Inlet2.F = f2_cmd
        self.f1_cmd = f1_cmd
        self.f2_cmd = f2_cmd
        self.Outlet.F = total_flow

        # Calcul du taux d'ouverture effectif (position de tige).
        self.opening = self.alpha * 100.0

        # Pertes de charge (loi Kv, litterature HVAC) : IDENTIQUES sur les deux
        # voies (meme noeud aval) -> ΔP = (Q_out/(Kv1+Kv2))² · ρ_rel, bornée.
        self.dp_in1_bar = self._delta_p_bar_kv(self.Inlet1, f1_cmd, kv1)
        self.dp_in2_bar = self._delta_p_bar_kv(self.Inlet2, f2_cmd, kv2)
        self.dp_straight_bar = self.dp_in1_bar      # voie directe (partie droite)
        self.dp_perp_bar = self.dp_in2_bar          # voie perpendiculaire
        self.dp_valve_bar = max(self.dp_in1_bar, self.dp_in2_bar)
        self._sync_delta_P_pa()

        # Enthalpie de mélange massique.
        if self.Outlet.F > 0:
            # Invariant n. 2 (02/12/2026) : une voie qui DEBITE sans enthalpie
            # etait melangee a h = 0 J/kg en silence -- refus nomme.
            for nom, port, f in (('Inlet1', self.Inlet1, f1_cmd), ('Inlet2', self.Inlet2, f2_cmd)):
                if f > 0 and port.h is None:
                    raise ValueError("Valve3Way : %s debite %.6g kg/s sans enthalpie "
                                     "(h = None) -- melange non calculable" % (nom, f))
            h1 = float(self.Inlet1.h) if self.Inlet1.h is not None else 0.0
            h2 = float(self.Inlet2.h) if self.Inlet2.h is not None else 0.0
            self.Outlet.h = mixing_enthalpy((f1_cmd, f2_cmd), (h1, h2), self.Outlet.F)
        else:
            self.Outlet.h = self.Inlet1.h if self.Inlet1.h is not None else self.Inlet2.h

        # --- Propagation de pression ---
        # PRIORITE (auto) : si la pression du PORT DE SORTIE est connue (imposee en
        # aval), la vanne remonte la pression d'ENTREE = P_sortie + dP (aval->amont,
        # a contre-courant du debit, comme TA_Valve.calculate_inverse). SINON repli
        # forward : P_sortie = P_entree - dP. (Idempotent : forward puis inverse
        # redonne la meme P_entree.)
        if self._use_upstream_pressure(self.Outlet):
            p_out = float(self.Outlet.P)
            # Voie directe (Inlet1) et voie perpendiculaire (Inlet2) remontent
            # chacune P_sortie + leur propre dP.
            self.Inlet1.P = max(self.MIN_VALID_PRESSURE_PA, p_out + self.dp_in1_bar * 1e5)
            self.Inlet2.P = max(self.MIN_VALID_PRESSURE_PA, p_out + self.dp_in2_bar * 1e5)
        else:
            # Forward : P_out = min(P1 - dP1, P2 - dP2).
            p1_out = None
            p2_out = None
            try:
                if self.Inlet1.P is not None:
                    p1_out = float(self.Inlet1.P) - (self.dp_in1_bar * 1e5)
            except Exception:
                p1_out = None
            try:
                if self.Inlet2.P is not None:
                    p2_out = float(self.Inlet2.P) - (self.dp_in2_bar * 1e5)
            except Exception:
                p2_out = None

            p_candidates = [p for p in (p1_out, p2_out) if p is not None]
            if p_candidates:
                self._set_p_silent(self.Outlet, max(self.MIN_VALID_PRESSURE_PA, min(p_candidates)))

        # Fluide de sortie: priorite a la branche 1 si renseignee.
        if self.Inlet1.fluid is not None:
            self.Outlet.fluid = self.Inlet1.fluid
        elif self.Inlet2.fluid is not None:
            self.Outlet.fluid = self.Inlet2.fluid

        # Mise à jour des propriétés thermo de la sortie.
        self.Outlet.calculate_properties()

        # Grandeurs pour la COURBE DE RÉSEAU (voie directe) : rho de référence et
        # perte de charge en Pa (le tracé générique attend des Pa).
        self.rho = self._design_rho()
        self.dp_straight_pa = self.dp_in1_bar * 1e5

        # Gain local du procédé vu par un régulateur : variation de la
        # température de sortie par unité d'ouverture (K par unité de α).
        self.gain_T_per_opening = self.local_temperature_gain()

    def local_temperature_gain(self, step=1e-3):
        """Gain local dT_sortie/dα (K par unité d'ouverture) au point courant.

        « The gain of a transfer function is the amount the output of the
        component changes per unit of change of input under steady-state
        conditions » (ASHRAE Fundamentals 2021, ch.7 p.7.2) ; la même page
        précise que ce gain dépend des conditions de fonctionnement, et la
        p.7.3 cite ce cas : « entering fluid temperatures at a coil affect the
        way the leaving temperature responds to the valve position ».

        Calcul par différence centrée sur la loi de mélange de la vanne
        elle-même (répartition Q_i ∝ Kv_i, mélange d'enthalpie), états
        d'entrée figés. Mode mélange seulement ; None si un état manque.
        Lecture seule : aucun port n'est modifié."""
        try:
            fluid = self.Inlet1.fluid or self.Inlet2.fluid
            h1, h2 = float(self.Inlet1.h), float(self.Inlet2.h)
            p_out = float(self.Outlet.P)
        except (TypeError, ValueError):
            return None
        if fluid is None:
            return None
        from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

        def t_out(a):
            kv1 = self._kv_from_opening(a, kvs=self.Kvs)
            kv2 = self._kv_from_opening(1.0 - a, kvs=self._kvs_bypass())
            x = kv1 / (kv1 + kv2)
            return ThermoPropsSI('T', 'P', p_out, 'H', x * h1 + (1.0 - x) * h2, fluid)

        a0 = self._clamp01(self.alpha)
        lo, hi = max(0.0, a0 - step), min(1.0, a0 + step)
        if hi <= lo:
            return None
        try:
            return (t_out(hi) - t_out(lo)) / (hi - lo)
        except Exception:
            return None

    def _calculate_diverting(self):
        """Calcul pour le mode répartition (1 entrée -> 2 sorties)."""
        # Pas d'écrêtage sur le débit total pour conserver strictement la masse.
        F_total = self._safe_flow(self.Inlet.F)
        self._update_design_flow_flag(F_total)
        
        # Répartition des débits selon alpha
        self.Outlet1.F = F_total * self.alpha
        self.Outlet2.F = F_total * (1 - self.alpha)
        self.f1_cmd = self.Outlet1.F
        self.f2_cmd = self.Outlet2.F
        
        # Calcul du taux d'ouverture effectif
        if F_total > 0:
            self.opening = (self.Outlet1.F / F_total) * 100.0
        else:
            self.opening = 0.0

        # Pertes de charge en mode repartition (diverting) :
        # - Outlet1 = VOIE DIRECTE (partie droite, face entree) -> Kvs direct (DN),
        #   loi Qv = Kvs * sqrt(DPv / densite) ;
        # - Outlet2 = VOIE PERPENDICULAIRE (bypass / decharge) -> Kvs_bypass.
        kv1 = self._kv_from_opening(self.alpha, kvs=self.Kvs)
        kv2 = self._kv_from_opening(1.0 - self.alpha, kvs=self._kvs_bypass())
        self.dp_in1_bar = self._delta_p_bar_kv(self.Inlet, self.Outlet1.F, kv1)
        self.dp_in2_bar = self._delta_p_bar_kv(self.Inlet, self.Outlet2.F, kv2)
        self.dp_straight_bar = self.dp_in1_bar      # voie directe (partie droite)
        self.dp_perp_bar = self.dp_in2_bar          # voie perpendiculaire (bypass)
        self.dp_valve_bar = max(self.dp_in1_bar, self.dp_in2_bar)
        self._sync_delta_P_pa()
        
        # Conservation de l'enthalpie
        self.Outlet1.h = self.Inlet.h
        self.Outlet2.h = self.Inlet.h
        
        # --- Propagation de pression ---
        # PRIORITE (auto) : si la pression de la SORTIE PRINCIPALE (Outlet1, voie
        # directe) est connue en aval -> on remonte l'entree P_in = P_out1 + dP1
        # (aval->amont) puis on en deduit la sortie bypass P_out2 = P_in - dP2.
        # SINON repli forward : P_out = P_in - dP a partir de l'entree.
        if self._use_upstream_pressure(self.Outlet1):
            pout1 = float(self.Outlet1.P)
            pin = max(self.MIN_VALID_PRESSURE_PA, pout1 + self.dp_in1_bar * 1e5)
            self.Inlet.P = pin
            self.Outlet2.P = max(self.MIN_VALID_PRESSURE_PA, pin - (self.dp_in2_bar * 1e5))
        else:
            try:
                pin = float(self.Inlet.P) if self.Inlet.P is not None else None
            except Exception:
                pin = None
            if pin is not None:
                self._set_p_silent(self.Outlet1, max(self.MIN_VALID_PRESSURE_PA, pin - (self.dp_in1_bar * 1e5)))
                self.Outlet2.P = max(self.MIN_VALID_PRESSURE_PA, pin - (self.dp_in2_bar * 1e5))
            else:
                self._set_p_silent(self.Outlet1, self.Inlet.P)
                self.Outlet2.P = self.Inlet.P
        self.Outlet2.calculate_properties()        # Mise à jour des propriétés
        self.Outlet1.calculate_properties()
        self.Outlet2.calculate_properties()

        # Grandeurs pour la COURBE DE RÉSEAU (voie directe) : rho + ΔP en Pa.
        self.rho = self._design_rho()
        self.dp_straight_pa = self.dp_in1_bar * 1e5

    def network_plot_kwargs(self):
        """Arguments de la COURBE DE RÉSEAU générique (même template que TA_Valve /
        StraightPipe) pour la VOIE DIRECTE (partie droite) de la vanne 3 voies :
        ΔP (Pa) en fonction du débit de la voie directe, au taux d'ouverture courant,
        avec le point de fonctionnement. Débit balayé = débit de la voie directe
        (Inlet1 en mélange/injection ; Inlet en répartition)."""
        import re, math as _math
        # Section de l'alésage nominal (DN) -> plage + lignes d'iso-vitesse.
        area = None
        mdn = re.search(r'(\d+)', str(getattr(self, "DN", "") or ""))
        if mdn:
            d_m = int(mdn.group(1)) / 1000.0
            area = _math.pi * d_m ** 2 / 4.0
        kvs = self._safe_float(self.Kvs, None)
        opening_pct = self._clamp01(self.alpha) * 100.0
        q_now = 0.0
        try:
            rho = self.rho or self._design_rho()
            f_direct = (self.Inlet1.F if self.mode == "mixing" else self.Inlet.F) or 0.0
            q_now = (f_direct / rho) * 3600.0
        except Exception:
            logging.getLogger(__name__).info("Erreur contournée : vanne : débit non calculé pour l'affichage", exc_info=True)
        info = [
            "DN: %s" % (getattr(self, "DN", "") or "-"),
            "Kvs voie directe: %.2f m³/h" % kvs if kvs else "Kvs: -",
            "Ouverture: %.0f %%" % opening_pct,
            "Débit voie directe: %.2f m³/h" % q_now,
            "ΔP voie directe: %.4f bar" % (getattr(self, "dp_in1_bar", 0.0) or 0.0),
        ]
        if self.mode == "mixing":
            set_flow = lambda m, F: setattr(m.Inlet1, "F", F)
            get_flow = lambda m: m.Inlet1.F
        else:
            set_flow = lambda m, F: setattr(m.Inlet, "F", F)
            get_flow = lambda m: m.Inlet.F
        label = "Voie directe (Kvs=%.2f)" % kvs if kvs else "Voie directe"
        return dict(
            dp_series=[("dp_straight_pa", "Voie directe")],
            set_flow=set_flow,
            get_flow=get_flow,
            area=area,
            title="Courbe de réseau - Vanne 3V (voie directe) %s" % (getattr(self, "DN", "") or ""),
            curve_label=label,
            info=info,
        )