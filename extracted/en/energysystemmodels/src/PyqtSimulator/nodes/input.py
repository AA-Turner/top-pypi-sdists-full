# -*- coding: utf-8 -*-
"""Nœud Source : source de fluide thermodynamique (fluide, débit, T, P imposés ;
l'enthalpie est calculée par CoolProp)."""

from PyqtSimulator.calc_conf import register_node, OP_NODE_INPUT
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, COOLPROP_FLUIDS
from PyqtSimulator.nodes.signal_bus import inject_incoming

from CoolProp.CoolProp import PropsSI
from ThermodynamicCycles.Source import Source
from ThermodynamicCycles.FluidPort.coolprop_mixtures import mixture_choices, resolve_fluid

# Fluides d'une SOURCE : corps purs + melanges geres par CoolProp (eau glycolee
# et autres solutions INCOMP, liquides caloporteurs, melanges predefinis).
# 2026-09-24 : l'eau glycolee n'etait pas selectionnable.
SOURCE_FLUIDS = list(COOLPROP_FLUIDS) + [f for f in mixture_choices()
                                          if f not in COOLPROP_FLUIDS]
# 2026-12-03 : AIR HUMIDE (melange CoolProp N2/O2/Ar/eau, FluidPort.humid_air) ;
# le champ « Concentration (%) » donne l'humidite relative, evaluee a (T, P)
# saisies par HAPropsSI (ASHRAE RP-1485). Option ajoutee : rien ne change pour
# les autres fluides.
HUMID_AIR_CHOICE = "Air humide (Concentration = humidité relative %)"
SOURCE_FLUIDS.append(HUMID_AIR_CHOICE)

# Melange a equation d'etat cubique de CoolProp (backend PR / SRK), construit a
# partir du champ « Composition » en FRACTIONS MOLAIRES et des noms CoolProp des
# corps (Methane, n-Propane...) : `PR::Methane[0.9]&Ethane[0.1]`. Ajoute le
# 2026-12-12 (VB86 : compresseur de gaz naturel de Haydary 2019 ex. 4.2,
# refroidisseur ex. 3.2, procede n-octane de Foo 2023). Option : les autres
# choix ne changent pas. Les kij absents de la base de CoolProp valent 0.
CUBIC_MIXTURE_CHOICES = {"Mélange Peng-Robinson (Composition, mol)": "PR",
                         "Mélange SRK (Composition, mol)": "SRK"}
SOURCE_FLUIDS.extend(CUBIC_MIXTURE_CHOICES)
PCRIT_RECHERCHE = "Recherché (titre du mélange)"
PCRIT_SAUTE = "Non recherché (calcul plus rapide)"


def cubic_mixture_fluid(backend, composition_text):
    """`PR::A[xa]&B[xb]` depuis « A:xa, B:xb » (fractions molaires, ramenees a 1)."""
    composition = {}
    for morceau in str(composition_text or '').replace(';', ',').split(','):
        if not morceau.strip():
            continue
        if ':' not in morceau:
            raise ValueError('composition illisible : %r. Attendu "espece:fraction, ..."'
                             % morceau.strip())
        espece, fraction = morceau.split(':', 1)
        composition[espece.strip()] = float(fraction.strip())
    if len(composition) < 2:
        raise ValueError("Mélange %s : au moins deux corps dans « Composition » "
                         "(noms CoolProp, fractions MOLAIRES)" % backend)
    total = sum(composition.values())
    if total <= 0:
        raise ValueError('composition de somme nulle')
    return '%s::' % backend + '&'.join('%s[%r]' % (e, v / total)
                                       for e, v in composition.items())


def resolve_source_fluid(choice, concentration, T_degC, P_bar):
    """Fluide CoolProp de la source ; air humide construit a (T, P, HR)."""
    if choice != HUMID_AIR_CHOICE:
        return resolve_fluid(choice, concentration)
    if concentration is None or str(concentration).strip() == '':
        raise ValueError("Air humide : humidité relative (%) requise dans "
                         "« Concentration mélange (%) »")
    rh = float(str(concentration).replace(',', '.')) / 100.0
    if not 0.0 <= rh <= 1.0:
        raise ValueError("Air humide : humidité relative hors de [0 ; 100] %%")
    from CoolProp.HumidAirProp import HAPropsSI
    from ThermodynamicCycles.FluidPort import humid_air as HA
    W = HAPropsSI('W', 'T', T_degC + 273.15, 'P', P_bar * 1e5, 'R', rh)
    return HA.humid_air_fluid(HA.x_water_from_W(W))


@register_node(OP_NODE_INPUT)
class CalcNode_Input(CalcNode):
    icon = "icons/iso_source_fluide.svg"
    op_code = OP_NODE_INPUT
    op_title = "Source"
    content_label_objname = "calc_node_input"

    # Positionnement éditable selon la forme du symbole

    STATUS_ICON_POS = (-10, -10)
    STATUS_ICON_SIZE = 24
    SOCKET_POS_OUTPUTS = [("right", 50, 0, 0)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)

    INPUTS = []
    OUTPUTS = [3]
    HEIGHT = 325
    # Unites de debit : le CHOIX ne fait que designer QUELLE variable du backend
    # renseigner. C'est le backend `Source.Object` qui gere lui-meme la conversion
    # vers le debit massique (aucune conversion cote node).
    FLOW_UNIT_ATTR = {
        "kg/s": "F", "kg/h": "F_kgh",
        "m3/s": "F_m3s", "m3/h": "F_m3h",
        "Sm3/s": "F_Sm3s", "Sm3/h": "F_Sm3h",   # standard ISO 2533 (15 degC)
        "Nm3/s": "F_Nm3s", "Nm3/h": "F_Nm3h",   # normal DIN 1343 (0 degC)
    }
    @classmethod
    def flow_unit_attr(cls, unit):
        """Variable du backend `Source.Object` a renseigner pour l'unite `unit`.

        CORRIGE LE 28/09/2026 : une unite absente de FLOW_UNIT_ATTR retombait
        SANS LE DIRE sur `F` (kg/s) -- « m³/h » ecrit avec l'exposant, dans deux
        scenes livrees, faisait prendre 10 m³/h pour 10 kg/s. L'exposant « ³ »
        est desormais lu comme « 3 » ; toute autre unite inconnue leve
        ValueError (le noeud passe en erreur avec ce message).
        """
        texte = str(unit).strip().replace("³", "3")
        if texte in cls.FLOW_UNIT_ATTR:
            return cls.FLOW_UNIT_ATTR[texte]
        raise ValueError(
            f"Source : unité de débit inconnue {unit!r} "
            f"(unités reconnues : {', '.join(cls.FLOW_UNIT_ATTR)})")

    CHOICES = [
        ("composition_basis", "Base de la composition",
         ["mole", "mass"], "mole"),
        ("fluid", "Type de fluide", SOURCE_FLUIDS, "ammonia"),
        ("flow_unit", "Unité de débit", list(FLOW_UNIT_ATTR), "kg/s"),
        # Condition limite RÉSEAU : "Débit imposé" (source de débit classique) ou
        # "Pression imposée" (source de PRESSION : le débit devient une INCONNUE
        # ÉMERGENTE, déterminé par l'équilibre du réseau — cf. point de
        # fonctionnement pompe ∩ réseau). En mode pression, le champ débit est grisé
        # (le réseau le fixe) et sa valeur sert d'estimation initiale.
        ("boundary", "Condition limite", ["Débit imposé", "Pression imposée"], "Débit imposé"),
        # Mélange CoolProp : la recherche du point critique (titre, état « supercritique ») coûte
        # 0,2 à 15 s au premier calcul d'une composition. « Non recherché » la saute : état calculé
        # à l'identique, titre et qualité du fluide laissés vides. Sans effet sur un corps pur.
        ("critical_point", "Point critique d'un mélange", [PCRIT_RECHERCHE, PCRIT_SAUTE], PCRIT_RECHERCHE),
    ]
    FIELDS = [
        ("f", "débit", 0.2777777),
        ("t", "Température (°C)", 15),
        ("p", "Pression (bar)", 1.01325),
        # Solutions INCOMP (eau glycolee, saumures...) : concentration en %,
        # massique ou volumique selon le fluide (indique dans son libelle).
        # Vide = non renseignee -> refus explicite si la solution l'exige.
        ("concentration", "Concentration mélange (%)", ""),
        # Courant MULTI-CONSTITUANTS (facultatif). Vide = corps pur, comportement
        # historique. La BASE est explicite : un melange gazeux se donne en mol%,
        # un liquide en wt% (Seader 2011, 1.7.2, p.24).
        ("composition", "Composition (espece:fraction, ...)", ""),
    ]
    FIELD_SIGNAL_ATTR = {
        "t": "Ti_degC",
        "p": "Pi_bar",
        "f": "F",
    }
    RESULTS = [
        ("t_eff", "Temp. effective (°C)"),
        ("p_eff", "Pression effective (bar)"),
    ]
    # Le combo d'unite de debit s'affiche SUR LA MEME LIGNE que le champ 'débit'.
    FIELD_UNIT_CHOICE = {"f": "flow_unit"}

    def _downstream_curve_pump(self, max_depth=64):
        """Détecte une pompe aval dont la courbe rend le débit émergent."""
        visited = {id(self)}
        queue = [(node, 1) for node in self.getChildrenNodes()]
        while queue:
            node, depth = queue.pop(0)
            marker = id(node)
            if marker in visited or depth > max_depth:
                continue
            visited.add(marker)
            if getattr(node, "op_code", None) == 260:
                try:
                    mode = node.choice("mode", "Courbe (3 points)")
                except Exception:
                    mode = ""
                if "impos" not in str(mode).lower():
                    return node
            queue.extend(
                (child, depth + 1) for child in node.getChildrenNodes()
            )
        return None

    def _flow_is_network_unknown(self):
        return (
            self.choice("boundary", "Débit imposé") == "Pression imposée"
            or self._downstream_curve_pump() is not None
        )

    def network_locked_fields(self):
        """Verrouille les champs imposés par le RÉSEAU (propagation), non saisissables.
          - « Pression imposée » (débit émergent) -> le champ DÉBIT est grisé : c'est
            l'équilibre réseau (pompe ∩ pertes) qui le fixe, pas la saisie.
          - Sinon, si une sortie aval impose la pression -> le champ PRESSION est grisé
            (la source ne fait que subir cette pression)."""
        locked = set()
        try:
            if self._flow_is_network_unknown():
                locked.add("f")           # débit émergent -> non saisissable
            elif self.downstream_imposed_pressure_bar() is not None:
                locked.add("p")
        except Exception:
            pass
        return locked

    def imposed_flow_kgs(self):
        """Débit imposé par cette source (kg/s) en mode « Débit imposé », sinon None
        (mode « Pression imposée » : le débit est émergent). Lu par les composants
        aval pour connaître la condition limite de débit du réseau."""
        try:
            if (
                self.choice("boundary", "Débit imposé") != "Débit imposé"
                or self._downstream_curve_pump() is not None
            ):
                return None
            model = getattr(self, "_model", None)
            f = getattr(getattr(model, "Outlet", None), "F", None)
            return float(f) if f is not None else None
        except Exception:
            return None

    def _charge_de_composition(self, fluide):
        """`fluid` du format historique, enrichi d'une composition si saisie.

        Vide -> le fluide tel quel : le comportement historique ne bouge pas.
        Sinon un dictionnaire `{fluid, backend, composition, basis}`, la meme
        convention que le melange de gaz humide du depot -- les noeuds qui
        lisent arr[1..3] ne voient aucune difference.
        """
        brut = (self.get_param_text('composition', '') or '').strip()
        if not brut:
            return fluide
        composition = {}
        for morceau in brut.replace(';', ',').split(','):
            if not morceau.strip():
                continue
            if ':' not in morceau:
                raise ValueError(
                    'composition illisible : %r. Attendu "espece:fraction, ..."'
                    % morceau.strip())
            espece, fraction = morceau.split(':', 1)
            composition[espece.strip()] = float(fraction)
        total = sum(composition.values())
        if total <= 0:
            raise ValueError('composition de somme nulle')
        # Normalisation : une saisie a 99,8 % n'est pas une erreur de l'operateur,
        # c'est un arrondi. Les fractions sont ramenees a 1 sans le signaler.
        composition = {e: v / total for e, v in composition.items()}
        return {
            'fluid': 'composition',
            'backend': 'composition',
            'composition': composition,
            'basis': self.choice('composition_basis', 'mole'),
            'T': self.num('t') + 273.15,
        }

    def evalImplementation(self):
        suppress_desc_dirty = bool(getattr(self, "_suppress_descendant_dirty", False))
        s_T = self.num("t")
        s_P = self.num("p")
        cubique = CUBIC_MIXTURE_CHOICES.get(self.choice("fluid"))
        try:
            if cubique:
                if self.choice('composition_basis', 'mole') != 'mole':
                    raise ValueError("Mélange %s : composition en base MOLAIRE "
                                     "(choisir « mole »)" % cubique)
                s_fluid = cubic_mixture_fluid(cubique,
                                              self.get_param_text("composition", ""))
            else:
                s_fluid = resolve_source_fluid(self.choice("fluid"),
                                               self.get_param_text("concentration", ""),
                                               s_T, s_P)
        except ValueError as exc:
            self.markInvalid(True)
            self.grNode.setToolTip(str(exc))
            self.value = None
            return None
        s_unit = self.choice("flow_unit", "kg/s")

        boundary = self.choice("boundary", "Débit imposé")
        pump_driven = self._downstream_curve_pump() is not None

        # Delegue au backend : on renseigne la variable de debit correspondant a
        # l'unite choisie ; Source.calculate() convertit en debit massique (kg/s).
        src = Source.Object()
        src.mixture_critical_point = self.choice("critical_point", PCRIT_RECHERCHE) != PCRIT_SAUTE
        src.fluid = s_fluid
        src.Ti_degC = s_T

        if boundary == "Pression imposée" or pump_driven:
            # SOURCE DE PRESSION : P imposée (borne réseau), DÉBIT ÉMERGENT. Le débit
            # est fixé par l'équilibre du réseau (point de fonctionnement pompe ∩
            # pertes), pas par la saisie. On part du débit émergent propagé si dispo
            # (`_emergent_flow_kgs`), sinon du champ comme ESTIMATION INITIALE.
            src.Pi_bar = s_P
            ef = getattr(self, "_emergent_flow_kgs", None)
            if ef is not None:
                src.F = float(ef)                    # débit réseau (kg/s)
            else:
                setattr(src, self.flow_unit_attr(s_unit), self.num("f"))
        else:
            # SOURCE DE DÉBIT (classique). PROPAGATION AVAL->AMONT : si une sortie aval
            # impose une pression (composée via imposed_pressure_bar, ex. P_sortie +
            # ΔP_vanne), la Source SUBIT cette pression au lieu de sa saisie. T
            # conservée, h recalculée par le backend à (P imposée, T) -> pas de dérive.
            p_net = self.downstream_imposed_pressure_bar()
            if p_net is not None and p_net > 0:
                s_P = float(p_net)
            src.Pi_bar = s_P
            setattr(src, self.flow_unit_attr(s_unit), self.num("f"))

        # Applique les signaux entrants (ex. T sortie Heater_Cooler -> Ti_degC)
        # juste avant le calcul de la source.
        inject_incoming(self, src)
        src.calculate()

        self.h = src.Outlet.h / 1000.0            # J/kg -> kJ/kg (format historique)
        # melange cubique : la composition est DANS le nom du fluide CoolProp
        charge = s_fluid if cubique else self._charge_de_composition(s_fluid)
        if isinstance(charge, dict) and charge.get('backend') == 'composition':
            charge['T'] = float(src.Ti_degC) + 273.15    # température reçue par signal comprise
        self.value = [charge, src.Outlet.F, s_P, self.h]
        self.df = src.df                          # expose tous les debits calcules
        self._model = src                         # bus de signaux (introspection/emission)
        self.show_result("t_eff", "%.3f" % float(src.Ti_degC))
        self.show_result("p_eff", "%.3f" % float(src.Pi_bar))

        self.markDirty(False)
        self.markInvalid(False)
        self.markDescendantsInvalid(False)
        if not suppress_desc_dirty:
            self.markDescendantsDirty()
        self.grNode.setToolTip("")
        if not suppress_desc_dirty:
            self.evalChildren()
        return self.value

