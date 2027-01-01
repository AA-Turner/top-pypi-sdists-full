# -*- coding: utf-8 -*-
"""Fenêtre de résultats de la simulation temporelle.

- Bâches à niveau variable : niveaux et puissances des pompes en fonction du
  temps, énergie consommée par pompe.
- Régulateurs PID (2026-09-24) : mesure et consigne de chaque boucle, et
  ouverture de la vanne pilotée, en secondes.
- Événements : bâche vide, débordement, régime non convergé.

Les séries viennent telles quelles de `HydraulicNetwork.simulate` et des
traces des boucles (`sim.pid_loops`) : rien n'est recalculé ici.
"""
from PyQt5.QtWidgets import (
    QDialog, QFileDialog, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget)

#: unites des grandeurs mesurables par un regulateur (adapters.nodal_network)
_UNITS = {"pressure_bar": "bar", "mass_flow_kgs": "kg/s", "volume_flow_m3h": "m³/h",
          "normal_volume_flow_Nm3h": "Nm³/h"}


def pid_summary_lines(sim):
    """Une ligne par boucle PID : consigne et mesure finales, ouverture finale.
    Utilisée aussi par les tests, sans Qt."""
    lines = []
    for lp in getattr(sim, "pid_loops", ()) or ():
        tr = lp.trace
        if not tr["t"]:
            continue
        unit = _UNITS.get(lp.sensor_attr, "")
        lines.append("%s : consigne %.4g %s, mesure %.4g %s, ouverture vanne %.1f %%"
                     % (lp.title, tr["setpoint"][-1], unit, tr["measurement"][-1], unit,
                        100.0 * tr["output"][-1]))
    return lines


class TimeSimulationDialog(QDialog):
    def __init__(self, sim, tank_titles, pump_titles, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Simulation temporelle")
        self.resize(820, 620)
        layout = QVBoxLayout(self)
        hours = [t / 3600.0 for t in sim.times]
        loops = [lp for lp in (getattr(sim, "pid_loops", ()) or ()) if lp.trace["t"]]
        try:
            import pyqtgraph as pg
            if sim.levels:
                p1 = pg.PlotWidget(title="Niveau des bâches (m)")
                p1.addLegend()
                p1.setLabel("bottom", "temps (h)")
                for i, (node, levels) in enumerate(sim.levels.items()):
                    p1.plot(hours, levels, pen=pg.mkPen(i, width=2),
                            name=tank_titles.get(node, node))
                layout.addWidget(p1)
            if sim.pump_power_W and not loops:
                p2 = pg.PlotWidget(title="Puissance des pompes (kW)")
                p2.addLegend()
                p2.setLabel("bottom", "temps (h)")
                for i, (name, power) in enumerate(sim.pump_power_W.items()):
                    n = min(len(hours), len(power))
                    p2.plot(hours[:n], [w / 1e3 for w in power[:n]], pen=pg.mkPen(i, width=2),
                            name=pump_titles.get(name, name))
                layout.addWidget(p2)
            for lp in loops:
                tr = lp.trace
                unit = _UNITS.get(lp.sensor_attr, "")
                pm = pg.PlotWidget(title="%s : mesure et consigne (%s)" % (lp.title, unit))
                pm.addLegend()
                pm.setLabel("bottom", "temps (s)")
                pm.plot(tr["t"], tr["setpoint"], pen=pg.mkPen(1, width=2, style=2),
                        name="consigne")
                pm.plot(tr["t"], tr["measurement"], pen=pg.mkPen(0, width=2), name="mesure")
                layout.addWidget(pm)
                pu = pg.PlotWidget(title="%s : ouverture de la vanne (%%)" % lp.title)
                pu.setLabel("bottom", "temps (s)")
                pu.plot(tr["t"], [100.0 * u for u in tr["output"]], pen=pg.mkPen(2, width=2))
                layout.addWidget(pu)
        except Exception as exc:          # pyqtgraph absent : le texte reste
            layout.addWidget(QLabel("Tracé indisponible : %s" % exc))
        duration = sim.times[-1] if sim.times else 0.0
        lines = ["Durée simulée : %s en %d pas — %s"
                 % ("%.2f h" % (duration / 3600.0) if duration >= 3600.0
                    else "%.0f s" % duration, sim.steps,
                    "terminée" if sim.completed else "INTERROMPUE")]
        lines += pid_summary_lines(sim)
        for name, e in sim.pump_energy_kWh.items():
            lines.append("Énergie %s : %.3f kWh" % (pump_titles.get(name, name), e))
        for t, text in sim.events:
            lines.append("⚠ t = %.2f h : %s" % (t / 3600.0, text))
        label = QLabel("\n".join(lines))
        label.setWordWrap(True)
        layout.addWidget(label)


class PasAPasDialog(QDialog):
    """Résultats d'une simulation pas à pas : un graphique par unité, avec les
    seules grandeurs qui varient ; toutes les valeurs sont dans l'export CSV."""

    def __init__(self, sim, parent=None):
        super().__init__(parent)
        from PyqtSimulator.simulation_pas_a_pas import echelle, groupes
        self.sim = sim
        self.setWindowTitle("Simulation temporelle")
        self.resize(860, 680)
        layout = QVBoxLayout(self)
        fin = sim.times[-1] + float(sim.frame["dt_s"].iloc[-1]) if sim.times else 0.0
        div, unite = echelle(fin)
        traces = groupes(sim.frame)
        zone, interieur = QScrollArea(self), QWidget()
        zone.setWidgetResizable(True)
        pile = QVBoxLayout(interieur)
        try:
            import pyqtgraph as pg
            x = [t / div for t in sim.times]
            for u, colonnes in traces:
                p = pg.PlotWidget(title=u or "Sans unité")
                p.setMinimumHeight(240)
                p.addLegend()
                p.setLabel("bottom", "temps (%s)" % unite)
                p.setLabel("left", u)
                for i, c in enumerate(colonnes):
                    p.plot(x, [float(v) for v in sim.frame[c]], pen=pg.mkPen(i, width=2),
                           name=str(c))
                pile.addWidget(p)
        except Exception as exc:          # pyqtgraph absent : le texte reste
            layout.addWidget(QLabel("Tracé indisponible : %s" % exc))
        zone.setWidget(interieur)
        layout.addWidget(zone, 1)
        lignes = ["Durée simulée : %.4g %s en %d pas — %s" % (
            fin / div, unite, sim.steps, "terminée" if sim.completed else "INTERROMPUE ou incomplète")]
        if not traces:
            lignes.append("Aucune grandeur n'a varié : vérifier la liaison de signal et la colonne choisie.")
        lignes += ["⚠ t = %.4g %s : %s" % (t / div, unite, e) for t, e in sim.events]
        label = QLabel("\n".join(lignes))
        label.setWordWrap(True)
        layout.addWidget(label)
        export = QPushButton("Exporter toutes les valeurs (CSV)…")
        export.clicked.connect(self._exporter)
        layout.addWidget(export)

    def _exporter(self):
        chemin, _ = QFileDialog.getSaveFileName(self, "Exporter", "simulation.csv", "CSV (*.csv)")
        if chemin:
            self.sim.frame.to_csv(chemin, sep=";", decimal=",", encoding="utf-8-sig")
