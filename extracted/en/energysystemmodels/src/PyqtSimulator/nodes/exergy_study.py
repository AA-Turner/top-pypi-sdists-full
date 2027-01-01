# -*- coding: utf-8 -*-
"""Nœud Analyse exergétique : le bilan est RELEVÉ sur la scène calculée
(10/11/2026).

Comme l'étude de pincement, ce nœud est AUTONOME, sans port fluide : il
n'appartient pas au procédé, il l'observe. Il lit, pour chaque composant à une
entrée et une sortie de fluide, le courant qui y entre et celui qui en sort,
et dresse le bilan exergétique avec `ThermodynamicCycles.Exergy`
(`ControlRegion`, `PlantExergyAnalysis` -- Kotas 1995) : rien n'est recalculé
ici, tout est délégué.

Ce que le nœud sait classer, et comment :

* MACHINES adiabatiques (compresseur, pompe, turbine) : le travail est
  F·(h_s − h_e) ; l'irréversibilité vaut T0·F·(s_s − s_e) ;
* composants ADIABATIQUES sans travail, à un ou plusieurs courants (mélangeur,
  ballon de flash, séparateur, diviseur, échangeurs à deux courants) :
  T0·(Σ F s_sortie − Σ F s_entrée), après vérification du bilan d'énergie ;
* LAMINAGE (détendeur) : purement dissipatif, pas de rendement (Kotas p.112) ;
* ÉCHANGE DE CHALEUR à un courant (condenseur, évaporateur, réchauffeur /
  refroidisseur à consigne) :
    - chaleur REÇUE sous l'ambiance : elle vient de l'enceinte refroidie, à la
      température `tfroid` ; son exergie SORT du composant, c'est le froid
      produit ;
    - chaleur REÇUE au-dessus de l'ambiance : elle vient de la source chaude,
      à la température `tchaud` ; son exergie est la ressource ;
    - chaleur CÉDÉE : rejetée à l'ambiance, son exergie est perdue.

Ce que le nœud ne fait PAS, et dit :

* un composant qu'il ne sait pas classer (hydraulique, air humide, chaudière,
  stockage...) est listé dans « Composants non analysés » : son
  irréversibilité n'est ni inventée ni comptée pour zéro en silence ;
* une chaleur reçue dont la source n'est pas renseignée (champ vide) écarte le
  composant, avec la raison ;
* une chaleur cédée est toujours comptée perdue à l'ambiance : la valorisation
  d'un rejet (pompe à chaleur, cogénération) n'est pas un produit ici ;
* un compresseur « refroidi » n'est pas adiabatique : il est écarté ;
* exergie PHYSIQUE seulement (limite du module `Exergy`) : pas de combustion.

Validation : R. Gicquel, *Energy Systems*, 2021, ch.11, Table 11.1, p.288 --
`test/PyqtSimulator/test_analyse_exergetique_ihm.py`.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_EXERGY_STUDY
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, make_fluid_port

from ThermodynamicCycles.Exergy import (ControlRegion, Environment,
                                        ExergyBalanceError, PlantExergyAnalysis)

#: Classes de nœuds, par famille. Les noms sont ceux des classes de nœuds.
MACHINES = frozenset({"CalcNode_Comp", "CalcNode_Pump", "CalcNode_Turb"})
LAMINAGES = frozenset({"CalcNode_Det"})
ECHANGES = frozenset({"CalcNode_Cond", "CalcNode_Evap", "CalcNode_Hext"})
#: Composants ADIABATIQUES et sans travail, à un ou plusieurs courants :
#: mélange, séparation, division, échange entre deux courants. Leur
#: irréversibilité est le seul bilan d'entropie, T0·(Σ F s_sortie − Σ F s_entrée).
#: Le bilan d'ÉNERGIE est vérifié avant : s'il ne se ferme pas, le composant
#: échange avec l'extérieur et il est écarté, pas analysé à tort.
ADIABATIQUES = frozenset({
    "CalcNode_Mixer", "CalcNode_FlashTank", "CalcNode_Separator",
    "CalcNode_Splitter", "CalcNode_NUT_HEX", "CalcNode_DTLM_HEX",
    "CalcNode_Pinch_HEX", "CalcNode_Discretized_HEX", "CalcNode_Evapocondenser",
})
#: Écart relatif toléré sur Σ F·h entre entrées et sorties d'un composant
#: adiabatique (arrondis des courants échangés entre nœuds, en kJ/kg).
ENERGY_BALANCE_RTOL = 1e-6
#: Frontières et outils : ni composants ni oublis, on ne les liste pas.
FRONTIERES = frozenset({"CalcNode_Input", "CalcNode_Input_P_h", "CalcNode_Output",
                        "CalcNode_Recycle", "CalcNode_Sensor", "CalcNode_AirSensor",
                        "CalcNode_PinchStudy", "CalcNode_ExergyStudy",
                        "CalcNode_TextNote"})

SIGNAL = 5


def _fluides(sockets):
    return [s for s in (sockets or []) if getattr(s, "socket_type", None) != SIGNAL]


def _courant(valeur, index=0):
    """[fluide, F, P, h] porté par une sortie, ou None."""
    if isinstance(valeur, (list, tuple)) and valeur and isinstance(valeur[0], (list, tuple)):
        valeur = valeur[index] if index < len(valeur) else None
    if (isinstance(valeur, (list, tuple)) and len(valeur) >= 4
            and isinstance(valeur[0], str)
            and all(isinstance(x, (int, float)) for x in valeur[1:4])):
        return list(valeur[:4])
    return None


@register_node(OP_NODE_EXERGY_STUDY)
class CalcNode_ExergyStudy(CalcNode):
    icon = "icons/iso_analyse_exergetique.svg"
    op_code = OP_NODE_EXERGY_STUDY
    op_title = "Analyse exergétique"
    content_label_objname = "calc_node_exergy_study"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 470
    #: Évalué par la fenêtre APRÈS le calcul de la scène (il la lit).
    OBSERVER_EVAL = True

    FIELDS = [
        ("t0", "Temperature ambiante T0 (degC)", 20.0),
        ("tfroid", "Enceinte refroidie (degC, vide = non renseignee)", ""),
        ("tchaud", "Source chaude (degC, vide = non renseignee)", ""),
    ]
    RESULTS = [
        ("nb", "Composants analyses / ecartes"),
        ("ressource", "Ressource exergetique (kW)"),
        ("produit", "Produit exergetique (kW)"),
        ("irr", "Irreversibilites totales (kW)"),
        ("rendement", "Rendement exergetique (%)"),
        ("emporte", "Exergie non bouclee (kW)"),
        ("detail", "Irreversibilites par composant"),
        ("ecartes", "Composants non analyses"),
    ]

    # ------------------------------------------------------------------
    def _temperature(self, cle):
        """Champ de température en K, ou None s'il est vide."""
        brut = str(self.get_param_text(cle, "")).strip()
        if not brut:
            return None
        return float(brut.replace(",", ".")) + 273.15

    def _composants(self):
        """(nœud, nom, [courants d'entrée], [courants de sortie]) des nœuds
        dont toutes les entrées de fluide sont reliées et calculées ; et la
        liste des (nom, raison) de ceux qu'on ne peut pas lire."""
        lus, illisibles, vus = [], [], {}
        for noeud in getattr(self.scene, "nodes", []) or []:
            if noeud is self:
                continue
            classe = type(noeud).__name__
            entrees, sorties = _fluides(noeud.inputs), _fluides(noeud.outputs)
            if classe in FRONTIERES or not (entrees or sorties):
                continue
            nom = str(getattr(noeud, "title", "") or getattr(noeud, "op_title", "") or classe)
            vus[nom] = vus.get(nom, 0) + 1
            if vus[nom] > 1:
                nom = "%s #%d" % (nom, vus[nom])
            if not entrees or not sorties:
                illisibles.append((nom, "composant sans entree ou sans sortie de fluide"))
                continue
            courants_e, raison = [], None
            for prise in entrees:
                aretes = list(getattr(prise, "edges", []) or [])
                if len(aretes) != 1:
                    raison = "entree non reliee"
                    break
                amont = aretes[0].start_socket
                if amont is prise:
                    amont = aretes[0].end_socket
                courant = _courant(getattr(amont.node, "value", None),
                                   getattr(amont, "index", 0))
                if courant is None:
                    raison = "courant d'entree non calcule ou non lisible"
                    break
                courants_e.append(courant)
            courants_s = []
            if raison is None:
                for rang in range(len(sorties)):
                    courant = _courant(getattr(noeud, "value", None), rang)
                    if courant is None:
                        raison = "courant de sortie non calcule ou non lisible"
                        break
                    courants_s.append(courant)
            if raison is not None:
                illisibles.append((nom, raison))
                continue
            lus.append((noeud, nom, courants_e, courants_s))
        return lus, illisibles

    def bilan(self):
        """Dresse le bilan. Rend un dict : `regions`, `ecartes`, `ressource`,
        `produit`, `irreversibilites`, `rendement`, `emporte`, `installation`."""
        env = Environment(T0=self.num("t0", 20.0) + 273.15)
        t_froid, t_chaud = self._temperature("tfroid"), self._temperature("tchaud")
        lus, ecartes = self._composants()
        regions = []
        travail_consomme = travail_produit = froid = chaleur = 0.0

        for noeud, nom, courants_e, courants_s in lus:
            classe = type(noeud).__name__
            ports_e = [make_fluid_port(c) for c in courants_e]
            ports_s = [make_fluid_port(c) for c in courants_s]
            for port in ports_e + ports_s:
                # un port dont on écrit P puis h n'a pas encore sa température
                port.calculate_properties()
            region = ControlRegion(nom, env)

            if classe in ADIABATIQUES:
                entrant = sum(p.F * p.h for p in ports_e)
                sortant = sum(p.F * p.h for p in ports_s)
                echelle = max(abs(entrant), abs(sortant), 1.0)
                if abs(entrant - sortant) > ENERGY_BALANCE_RTOL * echelle:
                    ecartes.append((nom, "bilan d'energie non ferme (%.3g kW) : "
                                         "echange avec l'exterieur"
                                    % ((sortant - entrant) / 1e3)))
                    continue
                for rang, port in enumerate(ports_e, start=1):
                    region.add_inlet(port, "in%d" % rang)
                for rang, port in enumerate(ports_s, start=1):
                    region.add_outlet(port, "out%d" % rang)
                region.calculate()
                regions.append(region)
                continue

            if len(ports_e) != 1 or len(ports_s) != 1:
                ecartes.append((nom, "composant non classe"))
                continue
            e, s = ports_e[0], ports_s[0]
            debit = e.F
            region.add_inlet(e, "in")
            region.add_outlet(s, "out")

            if classe in MACHINES:
                if classe == "CalcNode_Comp" and noeud.choice("cooled", "Non") == "Oui":
                    ecartes.append((nom, "compresseur refroidi : non adiabatique"))
                    continue
                travail = debit * (s.h - e.h)
                if travail >= 0.0:
                    region.add_work_input(travail, "arbre")
                    region.set_product(["in", "out"])
                    travail_consomme += travail
                else:
                    region.add_work_output(-travail, "arbre")
                    region.set_product(["arbre"])
                    travail_produit += -travail
            elif classe in LAMINAGES:
                pass                                    # purement dissipatif
            elif classe in ECHANGES:
                q = debit * (s.h - e.h)
                if q > 0.0:
                    sous_l_ambiance = 0.5 * (e.T + s.T) < env.T0
                    source = t_froid if sous_l_ambiance else t_chaud
                    if source is None:
                        ecartes.append((nom, "chaleur recue : %s non renseignee" % (
                            "enceinte refroidie" if sous_l_ambiance else "source chaude")))
                        continue
                    region.add_heat(q, source, "chaleur")
                    if sous_l_ambiance:
                        region.set_product(["chaleur"])     # le froid livré
                    else:
                        region.set_product(["in", "out"])   # l'exergie gagnée par le fluide
                elif q < 0.0:
                    region.add_heat(q, None, "rejet")       # perdu à l'ambiance
            else:
                ecartes.append((nom, "composant non classe"))
                continue

            region.calculate()        # lève si le second principe est violé
            if classe in ECHANGES and region.E_product is not None:
                if "chaleur" in (region._product_names or []):
                    froid += region.E_product
                else:
                    chaleur += region.E_fuel
            regions.append(region)

        net = travail_produit - travail_consomme
        if net > 0.0:
            ressource, produit = chaleur, net + froid
        else:
            ressource, produit = -net + chaleur, froid
        irreversibilites = sum(r.I for r in regions)
        installation = None
        if regions:
            installation = PlantExergyAnalysis(
                "scene", env, plant_fuel=ressource if ressource > 0.0 else None)
            for r in regions:
                installation.add_region(r)
            try:
                installation.calculate()
            except ExergyBalanceError:
                # composants hors bilan (chaîne ouverte) : les défauts
                # d'efficacité ne se rapportent plus à la ressource ; on garde
                # les irréversibilités relatives.
                installation.plant_fuel = None
                installation.calculate()
        return {
            "regions": regions, "ecartes": ecartes, "ressource": ressource,
            "produit": produit, "irreversibilites": irreversibilites,
            "rendement": (produit / ressource) if ressource > 0.0 and produit > 0.0 else None,
            "emporte": ressource - produit - irreversibilites,
            "installation": installation,
        }

    # ------------------------------------------------------------------
    def evalImplementation(self):
        try:
            b = self.bilan()
            regions, ecartes = b["regions"], b["ecartes"]
            self.show_result("nb", "%d / %d" % (len(regions), len(ecartes)))
            self.show_result(
                "ecartes", " | ".join("%s (%s)" % c for c in ecartes) or "-")
            if not regions:
                for cle in ("ressource", "produit", "irr", "rendement", "emporte"):
                    self.show_result(cle, "-")
                self.show_result("detail", "aucun composant analysable dans la scene")
                self.value = None
                self._model = None
                self.markInvalid(False)
                self.markDirty(False)
                self.grNode.setToolTip("Aucun composant analysable : relier et calculer "
                                       "le schema, renseigner les sources.")
                return self.value

            total = b["irreversibilites"]
            self.show_result("ressource", "%.3f" % (b["ressource"] / 1e3))
            self.show_result("produit", "%.3f" % (b["produit"] / 1e3))
            self.show_result("irr", "%.3f" % (total / 1e3))
            self.show_result("rendement", "-" if b["rendement"] is None
                             else "%.1f" % (100.0 * b["rendement"]))
            self.show_result("emporte", "%.3f" % (b["emporte"] / 1e3))
            self.show_result("detail", " | ".join(
                "%s %.3f kW (%.1f %%)" % (r.name, r.I / 1e3,
                                          100.0 * r.I / total if total > 0 else 0.0)
                for r in sorted(regions, key=lambda r: -r.I)))

            self._model = b["installation"]
            self.df = b["installation"].df
            self.value = [b["ressource"], b["produit"], total]
            self.markInvalid(False)
            self.markDirty(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as exc:
            self.markInvalid()
            self.grNode.setToolTip(str(exc))
            return None
