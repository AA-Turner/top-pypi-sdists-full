# -*- coding: utf-8 -*-
from PyQt5.QtCore import QTimer
import pandas as pd

from PyqtSimulator.calc_conf import OP_NODE_STRATIFIED_STORAGE, register_node
from PyqtSimulator.nodes.esm_node_helpers import CalcNode, fluid_out, fmt, make_fluid_port
from ThermodynamicCycles.Tank import StratifiedStorageTank


@register_node(OP_NODE_STRATIFIED_STORAGE)
class CalcNode_StratifiedStorage(CalcNode):
    icon = 'icons/iso_ballon_stratifie.svg'
    op_code = OP_NODE_STRATIFIED_STORAGE
    op_title = 'Ballon stratifie'
    content_label_objname = 'calc_node_stratified_storage'
    # Emplacement des sockets (editable) : ("side", y%, dx_px, dy_px).
    # Disposition "echangeur a paroi" CROISEE (4 coins) :
    #   - COTE GAUCHE : entree haute-gauche (hot_a)  -> sortie basse-gauche (cold_b)
    #   - COTE DROIT  : entree basse-droite (cold_a) -> sortie haute-droite (hot_b)
    # Couplage CROISE porte par le modele backend (couple_flows) :
    #   port_hot_b.F = port_cold_a.F  et  port_cold_b.F = port_hot_a.F.
    # => "le debit qui rentre a gauche = le debit qui sort a gauche" (idem droite),
    #    chaque cote conserve son debit, masse totale constante.
    SOCKET_POS_INPUTS = [("center", 50, -18, -20), ("center", 50, 18, 20)]
    SOCKET_POS_OUTPUTS = [("center", 50, 18, -20), ("center", 50, -18, 20)]
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)
    INPUTS = [2, 2]
    OUTPUTS = [1, 1]
    FIELDS = [
        ('height', 'Hauteur ballon (m)', 2.0),
        ('diameter', 'Diametre ballon (m)', 1.78412396043743),
        ('layers', 'Nombre de couches', 10),
        ('u_loss', 'Pertes U (W/m2K)', 1.0),
        ('ambient', 'Temperature ambiante (degC)', 12.0),
        ('initial', 'Temperature initiale (degC)', 12.0),
        ('step', 'Pas initial du modele (s)', 1.0),
        ('substeps', 'Sous-pas integration', 20),
    ]
    CHOICES = [
        ('auto_run', 'Evolution automatique', ['Oui', 'Non'], 'Oui'),
        # 09/12/2026 : conduction conservative entre couches (defaut du modele) ;
        # « historique » rejoue l'ancien calcul, qui creait de l'energie.
        ('conduction', 'Conduction entre couches', ['Conservative', 'Historique'], 'Conservative'),
    ]
    RESULTS = [
        ('top_t', 'Temperature haute (degC)'),
        ('bottom_t', 'Temperature basse (degC)'),
        ('layer_t', 'Temperatures strates haut -> bas (degC)'),
        ('volume', 'Volume ballon (m3)'),
        ('q_step', 'Energie du pas (kWh)'),
        ('stored', 'Energie stockee (kWh)'),
        ('cumul', 'Energie cumulee (kWh)'),
        ('power', 'Puissance ballon (W)'),
        ('volume_layer', 'Volume par strate (m3)'),
        ('mass', 'Masse eau ballon (kg)'),
        ('balance', 'Bilan massique (kg/s)'),
        ('steps_done', 'Pas physiques calcules'),
        ('elapsed', 'Temps simule (s)'),
        ('effective_substeps', 'Sous-pas effectifs (stabilité numérique)'),
    ]

    # --- pilotage par une série chronologique (nœud « Séries chronologiques ») ---
    # Pas de temps imposé de l'extérieur : l'horloge temps réel est suspendue et
    # chaque pas du fichier fait avancer le ballon de son vrai dt, depuis l'état
    # du pas précédent (jamais de retour à la T initiale).
    _sim_driven = False
    _sim_dt = None

    def reset_time_state(self):
        self._sim_driven = True
        self._sim_dt = None
        self._clock.stop()
        self.reset_dynamic_state()
        self._advance_requested = False

    def arm_time_step(self, dt_s):
        self._sim_dt = max(1e-6, float(dt_s))
        self._advance_requested = True

    def time_step_pending(self):
        return bool(self._advance_requested)

    def __init__(self, scene):
        self._tank_model = None
        self._model_signature = None
        self._advance_requested = False
        self._sim_steps = 0
        self._sim_elapsed = 0.0
        self._initial_step_seconds = 60.0
        self._initial_step_done = False
        self._realtime_step_seconds = 1.0
        # Historique (temps_s, energie_cumulee_kWh) pour le graphe energie temps reel.
        # Le 1er point = fin du pas initial (montre l'etat a l'instant du pas initial).
        self._energy_history = []
        super().__init__(scene)
        self._clock = QTimer()
        self._clock.timeout.connect(self._on_clock_tick)
        self._configure_clock()

    def _configure_clock(self):
        if not hasattr(self, '_clock'):
            return
        if self._sim_driven:
            self._clock.stop()
            return
        # Après le pas initial, l'évolution se fait en temps réel à 1 s.
        self._clock.setInterval(1000)
        if self.choice('auto_run', 'Oui') == 'Oui':
            self._clock.start()
        else:
            self._clock.stop()

    def onInputChanged(self, socket=None):
        self._configure_clock()
        super().onInputChanged(socket)

    def _on_clock_tick(self):
        if self._sim_driven or self.choice('auto_run', 'Oui') != 'Oui':
            return
        self._advance_requested = True
        self.markDirty()
        self.eval()

    def request_time_step(self):
        '''Demande un pas physique, utilisable aussi par une future horloge globale.'''
        self._advance_requested = True
        self.markDirty()
        return self.eval()

    def reset_dynamic_state(self):
        self._tank_model = None
        self._model_signature = None
        self._sim_steps = 0
        self._sim_elapsed = 0.0
        self._initial_step_seconds = max(1e-6, self.num('step', 60.0))
        self._initial_step_done = False
        self._energy_history = []
        self._advance_requested = True
        self.markDirty()

    def _structural_signature(self):
        return (
            max(1e-6, self.num('height', 2.0)),
            max(1e-6, self.num('diameter', 1.78412396043743)),
            max(3, int(round(self.num('layers', 10)))),
            self.num('initial', 12.0),
        )

    def evalOperation(self, input1, input2):
        hot_in = make_fluid_port(input1)
        cold_in = make_fluid_port(input2)
        # Couplage CROISE (echangeur a paroi), coherent avec le layout des sockets :
        #   - sortie DROITE (hot_b, haut-droite) = entree DROITE (cold_a, bas-droite)
        #   - sortie GAUCHE (cold_b, bas-gauche) = entree GAUCHE (hot_a, haut-gauche)
        # => chaque cote conserve son debit : "gauche in = gauche out", "droite in = droite out".
        hot_in_flow = hot_in.F if hot_in.F is not None else 0.0
        cold_in_flow = cold_in.F if cold_in.F is not None else 0.0
        expected_hot_out_flow = cold_in_flow   # sortie droite  <- entree droite (cold_a)
        expected_cold_out_flow = hot_in_flow   # sortie gauche  <- entree gauche (hot_a)
        signature = self._structural_signature()
        is_new = self._tank_model is None or signature != self._model_signature
        if is_new:
            self._tank_model = StratifiedStorageTank.Object()
            self._model_signature = signature
            self._sim_steps = 0
            self._sim_elapsed = 0.0
            self._initial_step_seconds = max(1e-6, self.num('step', 60.0))
            self._initial_step_done = False
            self._energy_history = []

        model = self._tank_model
        # Nettoyage défensif : si un ancien run (ou un ancien code) a branché ces
        # ports via Connect/Fluid_connect, on purge les callbacks et l'état de nœud
        # hydraulique pour éviter toute accumulation de Kirchhoff.
        for port in (model.port_hot_a, model.port_cold_a, model.port_hot_b, model.port_cold_b):
            port.callback = None
            port.node_id = None
            port.connected_inlets = []
            port.connected_outlets = []
            if hasattr(port, '_connected_port'):
                port._connected_port = None

        # Alimenter les ports d'entrée du modèle par COPIE DIRECTE des valeurs amont.
        # /!\ PAS de Fluid_connect ici : le ballon est un modèle DYNAMIQUE persistant,
        # ré-évalué à chaque pas. Reconnecter un port frais à chaque pas EMPILE des
        # liaisons dans le graphe hydraulique (Connect) ; le Kirchhoff SOMME alors les
        # débits accumulés (branch._F = Σ) -> le débit d'entrée du modèle = N × débit
        # source après N pas -> débits de sortie qui explosent. La copie directe évite
        # toute accumulation (le ballon n'a pas besoin du couplage réseau hydraulique).
        for mport, src in ((model.port_hot_a, hot_in), (model.port_cold_a, cold_in)):
            mport.fluid = src.fluid
            mport.F = src.F
            mport.P = src.P
            mport.h = src.h
        model.Hball, model.Dball, model.N, model.Tinit_degC = signature
        model.U = max(0.0, self.num('u_loss', 1.0))
        model.conduction_model = ('legacy' if self.choice('conduction', 'Conservative') == 'Historique'
                                  else 'conservatif')
        model.Tamb_degC = self.num('ambient', 12.0)
        # Pas initial : lu FRAIS depuis le champ tant qu'il n'est pas consommé, et
        # RE-ARME si l'utilisateur modifie le champ (nouveau saut voulu) — SANS
        # réinitialiser l'état thermique (ce n'est donc PAS un relancement de la sim,
        # conformément à "ne plus utiliser le pas pour relancer"). Défaut = 1 s.
        step_value = max(1e-6, self.num('step', 1.0))
        if self._sim_dt is not None:
            step_value = self._sim_dt
        if step_value != getattr(self, '_last_step_value', None):
            self._last_step_value = step_value
            self._initial_step_seconds = step_value
            self._initial_step_done = False
        if not self._initial_step_done:
            self._initial_step_seconds = step_value
        model.t = (self._initial_step_seconds
               if not self._initial_step_done
               else self._realtime_step_seconds)
        if self._sim_dt is not None:
            model.t = self._sim_dt
        model.n_substeps = max(1, int(round(self.num('substeps', 20))))
        # Couplage croisé des débits (échangeur à paroi) : porté par le MODÈLE backend
        # (couple_flows). INSTANTANÉ -> appelé à CHAQUE éval, même sans pas de temps,
        # pour que les débits de sortie suivent immédiatement les entrées (sinon, une
        # éval d'affichage sans avance laisserait les sorties figées).
        model.couple_flows()

        if is_new or self._advance_requested:
            model.Timestamp = self._sim_elapsed
            model.calculate()
            self._sim_steps += 1
            self._sim_elapsed += model.t
            # Historique energie stockee/destockee (cumul Qstr) vs temps. Le 1er point
            # enregistre correspond a la fin du pas initial (ex. 3600 s).
            self._energy_history.append((self._sim_elapsed, float(model.cumul_Qstr_kWh)))
            if len(self._energy_history) > 6000:      # borne memoire (~100 min a 1 s)
                self._energy_history = self._energy_history[-6000:]
            if not self._initial_step_done:
                self._initial_step_done = True
                self._configure_clock()

        # Garde-fou : les sorties du ballon doivent TOUJOURS refléter immédiatement
        # le CROISEMENT des entrées de CE cycle (renforce couple_flows côté modèle,
        # même sur une éval d'affichage sans pas de temps).
        model.port_hot_b.F = expected_hot_out_flow
        model.port_cold_b.F = expected_cold_out_flow
        self._advance_requested = False

        balance = hot_in.F + cold_in.F - model.port_hot_b.F - model.port_cold_b.F
        self.show_result('top_t', fmt(model.T_degC[0], '%.2f'))
        self.show_result('bottom_t', fmt(model.T_degC[-1], '%.2f'))
        self.show_result(
            'layer_t',
            ' | '.join(
                'T%d=%.2f' % (index, temperature)
                for index, temperature in enumerate(model.T_degC, start=1)
            ),
        )
        self.show_result('volume', fmt(model.V, '%.5f'))
        try:
            vlayer = 'haut=%.4f | milieu=%.4f | bas=%.4f' % (model.Vstr_1, model.Vstr, model.Vstr_N)
        except Exception:
            vlayer = '-'
        self.show_result('volume_layer', vlayer)
        self.show_result('mass', fmt((model.V * model.rho) if model.V is not None else None, '%.1f'))
        self.show_result('q_step', fmt(model.Qstr_kWh, '%.5f'))
        self.show_result('stored', fmt(model.Delta_u_kWh, '%.5f'))
        self.show_result('cumul', fmt(model.cumul_Qstr_kWh, '%.5f'))
        self.show_result('power', fmt(model.P_ballon, '%.2f'))
        self.show_result('balance', fmt(balance, '%.6f'))
        self.show_result('steps_done', str(self._sim_steps))
        self.show_result('elapsed', fmt(self._sim_elapsed, '%.1f'))
        self.show_result('effective_substeps', str(model.effective_substeps))

        # DataFrame enrichi : formaté comme l'affichage utilisateur (ordre +
        # arrondis stables) pour export/diagnostic direct.
        top_t_txt = fmt(model.T_degC[0], '%.2f')
        bottom_t_txt = fmt(model.T_degC[-1], '%.2f')
        # Le PROFIL de stratification est la raison d'etre du modele : un export
        # qui ne porte que le haut et le bas perd ce qui distingue un ballon
        # stratifie d'un ballon melange. Meme texte que l'affichage.
        layer_t_txt = ' | '.join(
            'T%d=%.2f' % (index, temperature)
            for index, temperature in enumerate(model.T_degC, start=1))
        volume_txt = fmt(model.V, '%.5f')
        q_step_txt = fmt(model.Qstr_kWh, '%.5f')
        stored_txt = fmt(model.Delta_u_kWh, '%.5f')
        balance_txt = fmt(balance, '%.6f')
        steps_txt = str(self._sim_steps)
        elapsed_txt = fmt(self._sim_elapsed, '%.1f')
        substeps_txt = str(model.effective_substeps)
        cumul_txt = fmt(model.cumul_Qstr_kWh, '%.5f')
        power_txt = fmt(model.P_ballon, '%.2f')
        mass_txt = fmt((model.V * model.rho) if model.V is not None else None, '%.1f')

        details = pd.DataFrame(
            {
                'StratifiedStorageNode': [
                    top_t_txt,
                    bottom_t_txt,
                    layer_t_txt,
                    volume_txt,
                    q_step_txt,
                    stored_txt,
                    balance_txt,
                    steps_txt,
                    elapsed_txt,
                    substeps_txt,
                    cumul_txt,
                    power_txt,
                    mass_txt,
                ]
            },
            index=[
                'Temperature haute (degC)',
                'Temperature basse (degC)',
                'Temperatures strates haut -> bas (degC)',
                'Volume ballon (m3)',
                'Energie du pas (kWh)',
                'Energie stockee (kWh)',
                'Bilan massique (kg/s)',
                'Pas physiques calcules',
                'Temps simule (s)',
                'Sous-pas effectifs (stabilité numérique)',
                'Energie cumulee (kWh)',
                'Puissance ballon (W)',
                'Masse eau ballon (kg)',
            ],
        )
        backend_df = getattr(model, 'df', None)
        self.df = pd.concat([details, backend_df]) if backend_df is not None else details

        self.value = [fluid_out(model.port_hot_b), fluid_out(model.port_cold_b)]
        return self.value

    def realtime_profile_data(self):
        """Profil température vs strates (LECTURE du modèle, aucun calcul ici).
        Strate 1 = haut (chaud) ; hauteur en ordonnée, température en abscisse."""
        m = getattr(self, "_tank_model", None)
        T = list(getattr(m, "T_degC", []) or []) if m is not None else []
        if not T:
            return None
        N = len(T)
        H = getattr(m, "Hball", None) or float(self.num("height", 2.0))
        # hauteur du centre de chaque strate depuis le bas (strate 0 = haut du ballon)
        heights = [H * (1.0 - (i + 0.5) / N) for i in range(N)]
        return {
            "title": "Profil de température — %d strates" % N,
            "x": T,
            "y": heights,
            "xlabel": "Température (°C)",
            "ylabel": "Hauteur ballon (m)",
            "color": "#d9534f",
            "marker": True,
        }

    def realtime_energy_data(self):
        """Serie temporelle energie stockee/destockee (cumul Qstr, kWh) vs temps (s).
        LECTURE de l'historique accumule, aucun calcul ici. Le 1er point correspond a
        la fin du pas initial (montre l'etat a l'instant du pas initial)."""
        hist = list(getattr(self, "_energy_history", []) or [])
        if not hist:
            return None
        xs = [p[0] for p in hist]
        ys = [p[1] for p in hist]
        return {
            "title": "Énergie stockée/déstockée (cumul) vs temps",
            "x": xs,
            "y": ys,
            "x0": xs[0],           # instant de fin du pas initial
            "y0": ys[0],
            "xlabel": "Temps simulé (s)",
            "ylabel": "Énergie cumulée (kWh)",
            "color": "#337ab7",
        }
