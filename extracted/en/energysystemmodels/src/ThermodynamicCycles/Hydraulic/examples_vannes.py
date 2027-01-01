"""Exemples d'utilisation — Suite 2 (Vannes : Globe, Gate, Ball, Butterfly).

Démonstration des 4 types de vannes (GlobeValve, GateValve, BallValve, 
ButterflyValve) avec comparaison de courbes de perte vs débit.

Date : 2026-07-27

Usage : ``python -m ThermodynamicCycles.Hydraulic.examples_vannes``. Jusqu'au
28/09/2026 les exemples s'exécutaient à l'import et plantaient dès l'exemple 1
(``set_opening`` appelé avant le raccordement : ``PropsSI`` avec P = None) ;
ils sont désormais dans ``main()`` et vérifiés par
``test/Hydraulic/test_scripts_exemples_hydrauliques.py``.
"""

import math
from ThermodynamicCycles.Source import Source
from ThermodynamicCycles.Connect import Fluid_connect

def main():
    """Exécute les exemples (rien ne s'exécute à l'import depuis le 28/09/2026)."""
    # ============================================================================
    # EXEMPLE 1 : Comparaison des 4 types de vannes (ouverture 100%)
    # ============================================================================
    print("=" * 80)
    print("EXEMPLE 1 : Comparaison des 4 types de vannes (complètement ouvertes)")
    print("=" * 80)

    from ThermodynamicCycles.Hydraulic import GlobeValve, GateValve, BallValve, ButterflyValve

    # Source commune
    source = Source.Object()
    source.fluid = "water"
    source.Ti_degC = 15
    source.Pi_bar = 3.0
    source.F = 1.5  # 1.5 kg/s
    source.calculate()

    # Vannes identiques
    config = {
        'd_hyd': 0.05,              # DN50
        'D_in_pouces': 2.0,
    }

    # Vanne GLOBE
    vanne_globe = GlobeValve.Object()
    for key, val in config.items():
        setattr(vanne_globe, key, val)
    vanne_globe.config = 'straight'  # Droite
    Fluid_connect(vanne_globe.Inlet, source.Outlet)  # raccorder AVANT set_opening, qui calcule
    vanne_globe.set_opening(100)

    # Vanne GATE
    vanne_gate = GateValve.Object()
    for key, val in config.items():
        setattr(vanne_gate, key, val)
    vanne_gate.bore_type = 'standard'
    Fluid_connect(vanne_gate.Inlet, source.Outlet)  # raccorder AVANT set_opening, qui calcule
    vanne_gate.set_opening(100)

    # Vanne BALL
    vanne_ball = BallValve.Object()
    for key, val in config.items():
        setattr(vanne_ball, key, val)
    vanne_ball.bore_type = 'standard'
    Fluid_connect(vanne_ball.Inlet, source.Outlet)  # raccorder AVANT set_opening, qui calcule
    vanne_ball.set_opening(100)

    # Vanne BUTTERFLY
    vanne_butterfly = ButterflyValve.Object()
    for key, val in config.items():
        setattr(vanne_butterfly, key, val)
    vanne_butterfly.center_type = 'centered'
    Fluid_connect(vanne_butterfly.Inlet, source.Outlet)  # raccorder AVANT set_opening, qui calcule
    vanne_butterfly.set_opening(100)

    print(f"Configuration : DN{int(vanne_globe.d_hyd*1000)}, débit {source.F:.2f} kg/s")
    print()
    print("Type          | Config/Type   | ζ (-)  | ΔP (Pa) | ΔP (bar)")
    print("-" * 60)
    print(f"Globe         | {vanne_globe.config:13s} | {vanne_globe.zeta:.4f} | {vanne_globe.delta_P:7.1f} | {vanne_globe.delta_P/100000:.5f}")
    print(f"Gate          | {vanne_gate.bore_type:13s} | {vanne_gate.zeta:.4f} | {vanne_gate.delta_P:7.1f} | {vanne_gate.delta_P/100000:.5f}")
    print(f"Ball          | {vanne_ball.bore_type:13s} | {vanne_ball.zeta:.4f} | {vanne_ball.delta_P:7.1f} | {vanne_ball.delta_P/100000:.5f}")
    print(f"Butterfly     | {vanne_butterfly.center_type:13s} | {vanne_butterfly.zeta:.4f} | {vanne_butterfly.delta_P:7.1f} | {vanne_butterfly.delta_P/100000:.5f}")
    print()

    # Ratio de perte (Globe = référence)
    print(f"Ratio ΔP par rapport à vanne GLOBE :")
    print(f"  Gate      : {vanne_gate.delta_P / vanne_globe.delta_P:.2f}x")
    print(f"  Ball      : {vanne_ball.delta_P / vanne_globe.delta_P:.2f}x")
    print(f"  Butterfly : {vanne_butterfly.delta_P / vanne_globe.delta_P:.2f}x")

    # ============================================================================
    # EXEMPLE 2 : Effet d'ouverture sur la vanne GLOBE
    # ============================================================================
    print("\n" + "=" * 80)
    print("EXEMPLE 2 : Effet d'ouverture sur la perte (vanne GLOBE droite)")
    print("=" * 80)

    source2 = Source.Object()
    source2.fluid = "water"
    source2.Ti_degC = 15
    source2.Pi_bar = 5.0
    source2.F = 2.0
    source2.calculate()

    vanne_globe2 = GlobeValve.Object()
    vanne_globe2.d_hyd = 0.05
    vanne_globe2.D_in_pouces = 2.0
    vanne_globe2.config = 'straight'
    Fluid_connect(vanne_globe2.Inlet, source2.Outlet)

    print(f"Débit : {source2.F:.2f} kg/s ({source2.F * 3600 / 998.2:.3f} m³/h)")
    print()
    print("Ouverture (%) | ζ (-)  | ΔP (Pa) | ΔP (bar) | P_sortie (bar)")
    print("-" * 60)

    for ouverture_pct in [20, 40, 60, 80, 100]:
        vanne_globe2.Outlet.callback = None  # la remise à zéro ne doit pas relancer un calcul
        vanne_globe2.Outlet.P = None  # rester en mode direct (P amont connue)
        vanne_globe2.set_opening(ouverture_pct)
        print(f"{ouverture_pct:5.0f}        | {vanne_globe2.zeta:.4f} | {vanne_globe2.delta_P:7.1f} | {vanne_globe2.delta_P/100000:8.5f} | {vanne_globe2.Outlet.P/100000:7.3f}")

    # ============================================================================
    # EXEMPLE 3 : Effet d'angle d'ouverture sur la vanne à BOULE
    # ============================================================================
    print("\n" + "=" * 80)
    print("EXEMPLE 3 : Perte en fonction de l'angle d'ouverture (vanne BOULE)")
    print("=" * 80)

    source3 = Source.Object()
    source3.fluid = "water"
    source3.Ti_degC = 15
    source3.Pi_bar = 4.0
    source3.F = 1.0
    source3.calculate()

    vanne_ball2 = BallValve.Object()
    vanne_ball2.d_hyd = 0.05
    vanne_ball2.D_in_pouces = 2.0
    vanne_ball2.bore_type = 'standard'
    Fluid_connect(vanne_ball2.Inlet, source3.Outlet)

    print(f"Débit : {source3.F:.2f} kg/s ({source3.F * 3600 / 998.2:.3f} m³/h)")
    print()
    print("Angle (°) | Ouverture (%) | ζ (-)   | ΔP (Pa) | ΔP (bar)")
    print("-" * 60)

    for angle in [10, 20, 30, 45, 60, 75, 90]:
        ouverture_pct = (angle / 90.0) * 100
        vanne_ball2.Outlet.callback = None  # la remise à zéro ne doit pas relancer un calcul
        vanne_ball2.Outlet.P = None  # rester en mode direct (P amont connue)
        vanne_ball2.set_opening(ouverture_pct)
        print(f"{angle:5.0f}     | {ouverture_pct:5.1f}        | {vanne_ball2.zeta:.5f} | {vanne_ball2.delta_P:7.1f} | {vanne_ball2.delta_P/100000:8.5f}")

    # ============================================================================
    # EXEMPLE 4 : Comparaison PAPILLON centré vs excentré
    # ============================================================================
    print("\n" + "=" * 80)
    print("EXEMPLE 4 : Papillon centré vs excentré (effet du design)")
    print("=" * 80)

    source4 = Source.Object()
    source4.fluid = "water"
    source4.Ti_degC = 15
    source4.Pi_bar = 3.5
    source4.F = 2.5
    source4.calculate()

    # Papillon CENTRÉ
    butterfly_centered = ButterflyValve.Object()
    butterfly_centered.d_hyd = 0.05
    butterfly_centered.D_in_pouces = 2.0
    butterfly_centered.center_type = 'centered'
    Fluid_connect(butterfly_centered.Inlet, source4.Outlet)  # raccorder AVANT set_opening, qui calcule
    butterfly_centered.set_opening(50)  # 50%

    # Papillon EXCENTRÉ
    butterfly_eccentric = ButterflyValve.Object()
    butterfly_eccentric.d_hyd = 0.05
    butterfly_eccentric.D_in_pouces = 2.0
    butterfly_eccentric.center_type = 'eccentric'
    Fluid_connect(butterfly_eccentric.Inlet, source4.Outlet)  # raccorder AVANT set_opening, qui calcule
    butterfly_eccentric.set_opening(50)  # 50%

    print(f"Débit : {source4.F:.2f} kg/s ({source4.F * 3600 / 998.2:.3f} m³/h)")
    print(f"Angle d'ouverture : 50% (45°)")
    print()
    print("Design      | K1   | K∞    | ζ (-)   | ΔP (Pa) | ΔP (bar)")
    print("-" * 60)
    print(f"Centré      | {butterfly_centered.K1:.2f} | {butterfly_centered.K_inf:.2f} | {butterfly_centered.zeta:.5f} | {butterfly_centered.delta_P:7.1f} | {butterfly_centered.delta_P/100000:8.5f}")
    print(f"Excentré    | {butterfly_eccentric.K1:.2f} | {butterfly_eccentric.K_inf:.2f} | {butterfly_eccentric.zeta:.5f} | {butterfly_eccentric.delta_P:7.1f} | {butterfly_eccentric.delta_P/100000:8.5f}")
    print()
    print(f"Différence  : {abs(butterfly_centered.delta_P - butterfly_eccentric.delta_P):.1f} Pa ({abs(butterfly_centered.delta_P - butterfly_eccentric.delta_P)/butterfly_centered.delta_P*100:.1f}%)")

    # ============================================================================
    # EXEMPLE 5 : Vanne GATE (standard vs passage intégral)
    # ============================================================================
    print("\n" + "=" * 80)
    print("EXEMPLE 5 : Vanne d'isolement (standard vs passage intégral)")
    print("=" * 80)

    source5 = Source.Object()
    source5.fluid = "water"
    source5.Ti_degC = 15
    source5.Pi_bar = 4.0
    source5.F = 3.0
    source5.calculate()

    # Gate STANDARD
    gate_std = GateValve.Object()
    gate_std.d_hyd = 0.05
    gate_std.D_in_pouces = 2.0
    gate_std.bore_type = 'standard'
    Fluid_connect(gate_std.Inlet, source5.Outlet)  # raccorder AVANT set_opening, qui calcule
    gate_std.set_opening(100)

    # Gate PASSAGE INTÉGRAL
    gate_fb = GateValve.Object()
    gate_fb.d_hyd = 0.05
    gate_fb.D_in_pouces = 2.0
    gate_fb.bore_type = 'full-bore'
    Fluid_connect(gate_fb.Inlet, source5.Outlet)  # raccorder AVANT set_opening, qui calcule
    gate_fb.set_opening(100)

    print(f"Débit : {source5.F:.2f} kg/s ({source5.F * 3600 / 998.2:.3f} m³/h)")
    print(f"Ouverture : 100%")
    print()
    print("Design         | K1   | K∞    | ζ (-)   | ΔP (Pa) | ΔP (bar) | Avantage")
    print("-" * 72)
    print(f"Standard       | {gate_std.K1:.2f} | {gate_std.K_inf:.2f} | {gate_std.zeta:.5f} | {gate_std.delta_P:7.1f} | {gate_std.delta_P/100000:8.5f} |")
    print(f"Passage intégr.| {gate_fb.K1:.2f} | {gate_fb.K_inf:.2f} | {gate_fb.zeta:.5f} | {gate_fb.delta_P:7.1f} | {gate_fb.delta_P/100000:8.5f} | -30% perte")

    # ============================================================================
    # EXEMPLE 6 : Synthèse — Choix de vanne selon application
    # ============================================================================
    print("\n" + "=" * 80)
    print("EXEMPLE 6 : Synthèse — Guide de sélection des vannes")
    print("=" * 80)

    print("""
    ╔════════════════╦════════════════════╦═════════════════════════════════════╗
    ║ TYPE DE VANNE  ║ UTILISATION        ║ CARACTÉRISTIQUES                    ║
    ╠════════════════╬════════════════════╬═════════════════════════════════════╣
    ║ GLOBE          ║ Régulation         ║ • Bonne linéarité de débit           ║
    ║ (Straight)     ║ et contrôle        ║ • Perte importante (~2.4 ζ)          ║
    ║                ║                    ║ • Encombrement vertical              ║
    ║                ║                    ║                                      ║
    ║ BALL           ║ Isolement rapide   ║ • Très basse perte (0.25 ζ)          ║
    ║ (Standard)     ║                    ║ • Fermeture à 90°                    ║
    ║                ║                    ║ • Passage linéaire                   ║
    ║                ║                    ║                                      ║
    ║ GATE           ║ Isolement, peu     ║ • Basse perte (0.35 ζ)               ║
    ║ (Standard)     ║ maintenance        ║ • Passage constant                   ║
    ║                ║                    ║ • Encombrement léger                 ║
    ║                ║                    ║                                      ║
    ║ BUTTERFLY      ║ Gros débits, HVAC  ║ • Très basse perte ouverte (~0.3ζ)  ║
    ║ (Centered)     ║                    ║ • Perte très rapide en fermeture     ║
    ║                ║                    ║ • Compact, léger                     ║
    ║                ║                    ║                                      ║
    ║ FULL-BORE      ║ Priorité débit     ║ • Perte minimale (-50% std)          ║
    ║ variants       ║ ou économie énergie║ • Encombrement identique             ║
    ║                ║                    ║ • Surcoût ~10-20%                    ║
    ╚════════════════╩════════════════════╩═════════════════════════════════════╝

    Recommandations HVAC/CVC :
      • Vannes d'équilibrage → GlobeValve (bonne précision)
      • Vannes 3/2 ou 4/3  → BallValve (commutation rapide) + contrôle débit par clapet
      • By-pass/séquence → ButterflyValve (gros débits, peu d'encombrement)
      • Isolement amont   → GateValve full-bore (perte minimale en ouverture)
    """)

    print("=" * 80)
    print("FIN DES EXEMPLES")
    print("=" * 80)


if __name__ == "__main__":
    import sys
    try:  # ζ, Δ, → : une console Windows en cp1252 ne les encode pas
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    main()
