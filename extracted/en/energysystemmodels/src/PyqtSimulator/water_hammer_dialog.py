# -*- coding: utf-8 -*-
"""Fenêtre de résultats du coup de bélier (fermeture d'une vanne).

Charges à l'amont et à l'aval de la vanne manœuvrée, en fonction du temps,
surpression et dépression extrêmes, ordre de grandeur de Joukowsky
(Frelin, BM 4 176, éq. 9 p.5), événements (cavitation, reflux au travers d'un
clapet) et approximations de la conversion. Rien n'est recalculé ici.
"""
import math

from PyQt5.QtWidgets import QDialog, QLabel, QVBoxLayout

G = 9.80665


def summary_lines(out, T_close, wave_speed):
    """Texte de synthese (utilise aussi par les tests, sans Qt)."""
    r, rep = out["result"], out["report"]
    up, down = out["upstream"], out["downstream"]
    h0 = r.node_heads[up][0]
    lines = [
        "Fermeture en %.3g s — pas de calcul %.4g s — %s"
        % (T_close, r.dt, "terminé" if r.completed else "INTERROMPU"),
        "Amont de la vanne : charge initiale %.2f m, max %.2f m (%+.2f m), min %.2f m"
        % (h0, r.max_head(up), r.max_head(up) - h0, r.min_head(up)),
        "Aval de la vanne : max %.2f m, min %.2f m" % (r.max_head(down), r.min_head(down)),
    ]
    q0 = abs(r.valve_flows[rep.closing_link][0])
    net = out["network"]
    pipe = next((p for p in net.pipes.values() if p.b == up), None)
    if pipe is not None and q0 > 0:
        dv = q0 / pipe.A
        lines.append("Joukowsky (fermeture instantanée, c = %.0f m/s) : %.1f m"
                     % (wave_speed, wave_speed * dv / G))
    for t, text in out["events"]:
        lines.append("⚠ t = %.3f s : %s" % (t, text))
    for text in rep.approximations:
        lines.append("≈ %s" % text)
    if rep.lumped_pipes:
        lines.append("≈ %d tuyau(x) court(s) traité(s) en pertes concentrées"
                     % len(rep.lumped_pipes))
    return lines


class WaterHammerDialog(QDialog):
    def __init__(self, out, T_close, wave_speed, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Coup de bélier")
        self.resize(860, 620)
        layout = QVBoxLayout(self)
        r = out["result"]
        try:
            import pyqtgraph as pg
            plot = pg.PlotWidget(title="Charge de part et d'autre de la vanne (m)")
            plot.addLegend()
            plot.setLabel("bottom", "temps (s)")
            plot.plot(r.times, r.node_heads[out["upstream"]], pen=pg.mkPen(0, width=2),
                      name="amont")
            plot.plot(r.times, r.node_heads[out["downstream"]], pen=pg.mkPen(1, width=2),
                      name="aval")
            layout.addWidget(plot)
        except Exception as exc:
            layout.addWidget(QLabel("Tracé indisponible : %s" % exc))
        label = QLabel("\n".join(summary_lines(out, T_close, wave_speed)))
        label.setWordWrap(True)
        layout.addWidget(label)
