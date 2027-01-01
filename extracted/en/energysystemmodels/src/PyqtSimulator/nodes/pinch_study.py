# -*- coding: utf-8 -*-
"""Nœud Étude de pincement : les flux sont RELEVÉS sur la scène, pas saisis.

L'utilisateur montait la table de flux à la main. Or les flux existent déjà :
chaque modèle simulé connaît ses températures d'entrée et de sortie et son
débit. Ce nœud balaye la scène, relève les flux (`PinchAnalysis.stream_inventory`,
headless), laisse l'utilisateur DÉCOCHER ceux qu'il n'intègre pas — comme on
désactive un flux dans ProSim — et lance l'étude.

⚠️ CE NŒUD EST AUTONOME, SANS PORT FLUIDE. Une étude de pincement n'est pas un
composant du procédé : elle l'OBSERVE. Lui donner des ports laisserait croire
qu'elle se branche en série sur un circuit.

TOUT COUPLE (ENTRÉE, SORTIE) N'EST PAS UN FLUX
----------------------------------------------
Un compresseur porte son air de 20 à 288 °C, mais par le TRAVAIL : le relever
ferait dimensionner un chauffage de 186 kW qui n'existe pas. Le module
`stream_inventory` écarte donc les machines, coche les échangeurs, et relève le
reste DÉCOCHÉ — un modèle qu'il ne sait pas classer n'est ni ignoré ni intégré
d'office, c'est l'utilisateur qui trancherait sinon à son insu.
"""

from PyqtSimulator.calc_conf import register_node, OP_NODE_PINCH_STUDY
from PyqtSimulator.nodes.esm_node_helpers import CalcNode

from PinchAnalysis import PinchAnalysis
from PinchAnalysis import stream_inventory as inventaire

SEPARATEUR = ";"


@register_node(OP_NODE_PINCH_STUDY)
class CalcNode_PinchStudy(CalcNode):
    icon = "icons/iso_etude_pincement.svg"
    op_code = OP_NODE_PINCH_STUDY
    op_title = "Étude de pincement"
    content_label_objname = "calc_node_pinch_study"

    SOCKET_POS_INPUTS = []
    SOCKET_POS_OUTPUTS = []
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = []
    OUTPUTS = []
    HEIGHT = 470

    FIELDS = [
        ("dtmin", "Delta T min (K)", 10.0),
        ("u", "U global pour le reseau d'echangeurs (W/m2K)", 500.0),
        ("tamb", "Temperature d'ambiance (degC)", 25.0),
        ("mcpamb", "mCp du refroidissement vers l'ambiance (kW/K, 0 = aucun)", 0.0),
        ("tambdep", "Depart du refroidissement ambiance (degC, 0 = auto)", 0.0),
        ("exclus", "Flux exclus (noms separes par ;)", ""),
    ]
    RESULTS = [
        ("nb", "Flux releves / integres"),
        ("chaud", "Besoin de chauffage (kW)"),
        ("froid", "Besoin de refroidissement (kW)"),
        ("recup", "Recuperation de chaleur (kW)"),
        ("tpinch", "Temperature de pincement (degC)"),
        ("liste", "Flux integres"),
        ("ecartes", "Flux releves mais decoches"),
    ]

    # ------------------------------------------------------------------
    # Relevé des flux de la scène
    # ------------------------------------------------------------------
    def _modeles_de_la_scene(self):
        """(nom affiché, modèle) de chaque nœud de la scène qui en porte un.

        Le nom est celui que l'utilisateur voit sur le nœud : une étude qui
        nomme ses flux « StraightPipe » trois fois n'est pas exploitable.
        """
        modeles, vus = [], {}
        for noeud in getattr(self.scene, "nodes", []) or []:
            if noeud is self:
                continue
            modele = getattr(noeud, "_model", None)
            if modele is None:
                continue
            nom = (getattr(noeud, "_display_name", "")
                   or getattr(noeud, "title", "")
                   or getattr(noeud, "op_title", "")
                   or type(modele).__module__.rsplit(".", 1)[-1])
            nom = str(nom)
            # Deux echangeurs du meme type portent le meme titre : sans
            # distinction, la table de flux devient illisible et l'utilisateur
            # ne peut pas decocher l'un sans l'autre.
            vus[nom] = vus.get(nom, 0) + 1
            if vus[nom] > 1:
                nom = "%s #%d" % (nom, vus[nom])
            modeles.append((nom, modele))
        return modeles

    def _noms_exclus(self):
        brut = self.get_param_text("exclus", "")
        return {nom.strip() for nom in str(brut).split(SEPARATEUR) if nom.strip()}

    def releve_des_flux(self):
        """Flux de la scène, exclusions de l'utilisateur appliquées.

        Le refroidissement vers l'ambiance est ajouté en UTILITÉ froide quand un
        mCp lui est donné : il absorbe ce que l'intégration n'a pas pu placer, il
        ne se récupère pas.
        """
        dtmin = self.num("dtmin", 10.0)
        flux = inventaire.inventory(self._modeles_de_la_scene(), dTmin2=dtmin / 2.0)
        exclus = self._noms_exclus()
        for f in flux:
            if f.name in exclus:
                f.integration = False

        mcp_ambiance = self.num("mcpamb", 0.0)
        if mcp_ambiance > 0:
            t_ambiance = self.num("tamb", 25.0)
            depart = self.num("tambdep", 0.0)
            if depart <= 0:
                chauds = [f.Ti for f in flux if f.integration and f.stream_type == "HS"]
                depart = max(chauds) if chauds else t_ambiance + 10.0
            if depart > t_ambiance:
                ambiance = inventaire.ambient_cooling_stream(
                    "Refroidissement ambiance", depart, t_ambiance,
                    mcp_ambiance, dTmin2=dtmin / 2.0)
                ambiance.integration = ambiance.name not in exclus
                ambiance.id = len(flux) + 1
                flux.append(ambiance)
        return flux

    def pinch_stream_table(self):
        """Table de sélection affichée par le dialogue (case à cocher par flux).

        Contrat lu par `ParamDialog` : `colonnes`, `lignes` et `exclus`. Le
        dialogue écrit en retour dans le champ `exclus`, qui est sérialisé avec
        la scène -- le choix de l'utilisateur survit donc à l'enregistrement.
        """
        flux = self.releve_des_flux()
        lignes = []
        for f in flux:
            lignes.append({
                "nom": f.name,
                "integre": bool(f.integration),
                "type": "chaud" if f.stream_type == "HS" else "froid",
                "Ti": f.Ti, "To": f.To, "mCp": f.mCp,
                "duty": f.duty_kW, "source": f.source, "note": f.note,
            })
        return {
            "colonnes": ("Integrer", "Flux", "Type", "Ti (degC)", "To (degC)",
                         "mCp (kW/K)", "Puissance (kW)", "Remarque"),
            "lignes": lignes,
            "exclus": sorted(self._noms_exclus()),
        }

    def appliquer_selection(self, noms_exclus):
        """Écrit la sélection de l'utilisateur dans le champ sérialisé."""
        self.set_param("exclus", SEPARATEUR.join(sorted(set(noms_exclus))))
        self.markDirty()
        return self.eval()

    # ------------------------------------------------------------------
    def evalImplementation(self):
        try:
            flux = self.releve_des_flux()
            integres = [f for f in flux if f.integration]
            self.show_result("nb", "%d / %d" % (len(flux), len(integres)))
            self.show_result(
                "ecartes",
                " | ".join(f.name for f in flux if not f.integration) or "-")

            chauds = [f for f in integres if f.stream_type == "HS"]
            froids = [f for f in integres if f.stream_type == "CS"]
            if not chauds or not froids:
                for cle in ("chaud", "froid", "recup", "tpinch"):
                    self.show_result(cle, "-")
                self.show_result(
                    "liste",
                    "il faut au moins un flux chaud ET un flux froid "
                    "(%d chaud(s), %d froid(s))" % (len(chauds), len(froids)))
                self.value = None
                self.markInvalid(False)
                self.markDirty(False)
                self.grNode.setToolTip(
                    "Aucune integration possible : cocher au moins un flux de "
                    "chaque sens.")
                return self.value

            table = inventaire.to_dataframe(integres)
            etude = PinchAnalysis.Object(table, U=self.num("u", 500.0))
            self._model = etude
            self.df = etude.stream_list

            self.show_result("chaud", "%.3f" % float(etude.Heating_duty))
            self.show_result("froid", "%.3f" % float(etude.Cooling_duty))
            self.show_result("recup", "%.3f" % float(etude.heat_recovery))
            self.show_result("tpinch", "%.2f" % float(etude.Pinch_Temperature))
            self.show_result("liste", " | ".join(f.name for f in integres))

            self.value = [float(etude.Heating_duty), float(etude.Cooling_duty),
                          float(etude.heat_recovery)]
            self.markInvalid(False)
            self.markDirty(False)
            self.grNode.setToolTip("")
            return self.value
        except Exception as exc:
            self.markInvalid()
            self.grNode.setToolTip(str(exc))
            return None
