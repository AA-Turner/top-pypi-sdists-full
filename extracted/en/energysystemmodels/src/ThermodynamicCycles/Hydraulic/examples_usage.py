"""Exemples d'utilisation — Module Hydraulique amélioré

Démonstration des 5 nouveaux modèles (Hooper 2K, Darby 3K, Orifice, 
GeneralValve, CheckValve) avec cas réalistes.

Date : 2026-07-27

Usage : ``python -m ThermodynamicCycles.Hydraulic.examples_usage``. Jusqu'au
28/09/2026 les exemples s'exécutaient à l'import et plantaient à l'exemple 3
(pression négative envoyée à CoolProp) ; ils sont désormais dans ``main()`` et
vérifiés par ``test/Hydraulic/test_scripts_exemples_hydrauliques.py``.
"""

import math
from ThermodynamicCycles.Source import Source
from ThermodynamicCycles.Sink import Sink
from ThermodynamicCycles.Connect import Fluid_connect

def main():
    """Exécute les exemples (rien ne s'exécute à l'import depuis le 28/09/2026)."""
    # ============================================================================
    # EXEMPLE 1 : Comparaison Hooper 2K vs Darby 3K
    # ============================================================================
    print("=" * 70)
    print("EXEMPLE 1 : Comparaison Hooper 2K vs Darby 3K")
    print("=" * 70)

    from ThermodynamicCycles.Hydraulic import HooperMethod2K, DarbyMethod3K

    # Configuration identique pour les deux
    configs = {
        'd_hyd': 0.05,              # 50 mm
        'D_in_pouces': 2.0,
        'K1': 0.5,
        'K_inf': 0.3,
    }

    # Source d'eau
    source = Source.Object()
    source.fluid = "water"
    source.Ti_degC = 15
    source.Pi_bar = 3.0
    source.F = 1.0  # 1 kg/s
    source.calculate()

    # Singularité 2K (Hooper)
    sing_2k = HooperMethod2K.Object()
    for key, val in configs.items():
        setattr(sing_2k, key, val)
    Fluid_connect(sing_2k.Inlet, source.Outlet)
    sing_2k.calculate()

    # Singularité 3K (Darby)
    sing_3k = DarbyMethod3K.Object()
    for key, val in configs.items():
        setattr(sing_3k, key, val)
    sing_3k.Kd = 1.0
    Fluid_connect(sing_3k.Inlet, source.Outlet)
    sing_3k.calculate()

    print(f"Débit : {source.F:.2f} kg/s")
    print(f"Pression amont : {sing_2k.Inlet.P/100000:.2f} bar")
    print(f"Vitesse : {sing_2k.V:.3f} m/s")
    print(f"Reynolds : {sing_2k.Re:.0f}")
    print()
    print(f"Hooper 2K   : ζ = {sing_2k.zeta:.5f}, ΔP = {sing_2k.delta_P:.1f} Pa ({sing_2k.delta_P/100000:.5f} bar)")
    print(f"Darby 3K    : ζ = {sing_3k.zeta:.5f}, ΔP = {sing_3k.delta_P:.1f} Pa ({sing_3k.delta_P/100000:.5f} bar)")
    print(f"Écart       : {abs(sing_3k.delta_P - sing_2k.delta_P):.1f} Pa ({abs(sing_3k.delta_P - sing_2k.delta_P)/sing_2k.delta_P*100:.1f}%)")

    # ============================================================================
    # EXEMPLE 2 : Orifice mince vs épais
    # ============================================================================
    print("\n" + "=" * 70)
    print("EXEMPLE 2 : Orifice mince vs épais")
    print("=" * 70)

    from ThermodynamicCycles.Hydraulic import Orifice

    # Même débit et source
    source2 = Source.Object()
    source2.fluid = "water"
    source2.Ti_degC = 15
    source2.Pi_bar = 3.0
    source2.F = 0.5
    source2.calculate()

    # Orifice mince (t = 1 mm)
    orifice_thin = Orifice.Object()
    orifice_thin.D1 = 0.05      # DN50
    orifice_thin.d = 0.025      # Réduit à DN25
    orifice_thin.L = 0.001      # 1 mm (mince)
    orifice_thin.orifice_type = 'thin'
    Fluid_connect(orifice_thin.Inlet, source2.Outlet)
    orifice_thin.calculate()

    # Orifice épais (t = 30 mm)
    orifice_thick = Orifice.Object()
    orifice_thick.D1 = 0.05
    orifice_thick.d = 0.025
    orifice_thick.L = 0.030     # 30 mm (épais)
    orifice_thick.orifice_type = 'thick'
    Fluid_connect(orifice_thick.Inlet, source2.Outlet)
    orifice_thick.calculate()

    print(f"Configuration : D1={orifice_thin.D1*1000:.0f}mm, d={orifice_thin.d*1000:.0f}mm")
    print(f"Débit : {source2.F:.2f} kg/s ({source2.F * 3600 / 998.2:.4f} m³/h)")
    print()
    print(f"Orifice mince (L=1mm)   : ζ = {orifice_thin.zeta_total:.4f}, ΔP = {orifice_thin.delta_P:.1f} Pa")
    print(f"Orifice épais (L=30mm)  : ζ = {orifice_thick.zeta_total:.4f}, ΔP = {orifice_thick.delta_P:.1f} Pa")
    print(f"Rapport ΔP_épais/ΔP_mince : {orifice_thick.delta_P/orifice_thin.delta_P:.2f}x")

    # ============================================================================
    # EXEMPLE 3 : Vanne générique avec courbe d'ouverture
    # ============================================================================
    print("\n" + "=" * 70)
    print("EXEMPLE 3 : Vanne générique avec courbe d'ouverture")
    print("=" * 70)

    from ThermodynamicCycles.Hydraulic import GeneralValve

    # Source identique
    source3 = Source.Object()
    source3.fluid = "water"
    source3.Ti_degC = 15
    source3.Pi_bar = 5.0
    source3.F = 2.0
    source3.calculate()

    # Vanne avec Kvs=25 m³/h (standard pour DN50)
    vanne = GeneralValve.Object()
    vanne.Kvs = 25.0
    vanne.D_mm = 50
    vanne.cv_curve = vanne._equal_percentage_curve  # Logarithmique (défaut)
    Fluid_connect(vanne.Inlet, source3.Outlet)

    # Tester plusieurs ouvertures
    print(f"Vanne : Kvs = {vanne.Kvs} m³/h, D = {vanne.D_mm} mm")
    print(f"Débit : {source3.F:.2f} kg/s ({source3.F * 3600 / 998.2:.2f} m³/h)")
    print()
    print("Ouverture (%) | Kv (m³/h) | ΔP (Pa) | ΔP (bar)")
    print("-" * 48)

    for ouverture_pct in [10, 25, 50, 75, 100]:
        # Rester en mode DIRECT (P amont connue) : un Outlet.P laissé par le
        # calcul précédent ferait passer la vanne en mode inverse, qui
        # réécrirait la pression de la source.
        vanne.Outlet.callback = None  # la remise à zéro ne doit pas relancer un calcul
        vanne.Outlet.P = None
        try:
            vanne.set_opening(ouverture_pct)
        except ValueError:
            # Perte (Q/Kv)² > pression amont : la vanne ne peut pas passer
            # ce débit à cette ouverture (refus explicite du modèle).
            print(f"{ouverture_pct:5.0f}        | {vanne.Kv_effective:8.2f}   | {vanne.delta_P:7.0f}  | > P amont : débit impossible")
            continue
        print(f"{ouverture_pct:5.0f}        | {vanne.Kv_effective:8.2f}   | {vanne.delta_P:7.1f}  | {vanne.delta_P/100000:7.4f}")

    # ============================================================================
    # EXEMPLE 4 : Clapet anti-retour
    # ============================================================================
    print("\n" + "=" * 70)
    print("EXEMPLE 4 : Clapet anti-retour (flux direct et inverse)")
    print("=" * 70)

    from ThermodynamicCycles.Hydraulic import CheckValve

    # Source
    source4 = Source.Object()
    source4.fluid = "water"
    source4.Ti_degC = 15
    source4.Pi_bar = 2.0
    source4.F = 1.0  # Flux positif d'abord
    source4.calculate()

    # Clapet swing
    clapet = CheckValve.Object()
    clapet.d_hyd = 0.05
    clapet.check_type = 'swing'
    clapet.dp_crack = 500
    Fluid_connect(clapet.Inlet, source4.Outlet)

    print(f"Clapet type : {clapet.check_type.upper()}")
    print(f"Diamètre : {clapet.d_hyd*1000:.0f} mm")
    print()

    # Flux direct (positif)
    print("FLUX DIRECT (Normal)")
    clapet.calculate()
    print(f"  Débit : {clapet.m_flow:.2f} kg/s")
    print(f"  Direction : {clapet.flow_direction}")
    print(f"  État : {'OUVERT' if clapet.is_open else 'FERMÉ'}")
    print(f"  ζ : {clapet.zeta:.4f}")
    print(f"  ΔP : {clapet.delta_P:.1f} Pa ({clapet.delta_P/100000:.4f} bar)")
    print()

    # Flux inverse (négatif)
    print("FLUX INVERSE (Antirefoulement)")
    source4.F = -0.5  # Flux inverse
    source4.calculate()     # la source doit être recalculée pour publier ce débit
    Fluid_connect(clapet.Inlet, source4.Outlet)  # la connexion COPIE l'état : la refaire
    clapet.Outlet.callback = None  # la remise à zéro ne doit pas relancer un calcul
    clapet.Outlet.P = None  # rester en mode direct (P amont connue)
    clapet.calculate()
    print(f"  Débit : {clapet.m_flow:.2f} kg/s")
    print(f"  Direction : {clapet.flow_direction}")
    print(f"  État : {'OUVERT' if clapet.is_open else 'FERMÉ'}")
    print(f"  ΔP crack : {clapet.delta_P:.1f} Pa ({clapet.delta_P/100000:.4f} bar)")
    print(f"  Débit aval : {clapet.Outlet.F:.2f} kg/s (débit inverse retenu : {clapet.blocked_flow:.2f} kg/s)")

    # ============================================================================
    # EXEMPLE 5 : Circuit complet avec tous les modèles
    # ============================================================================
    print("\n" + "=" * 70)
    print("EXEMPLE 5 : Circuit complet")
    print("=" * 70)

    print("""
    Configuration circuit :
        Source → CheckValve → GeneralValve → Orifice → Sink
    
    Objectif : Montrer les calculs en cascade et la propagation de pression
    """)

    # Source
    source_circuit = Source.Object()
    source_circuit.fluid = "water"
    source_circuit.Ti_degC = 15
    source_circuit.Pi_bar = 4.0
    source_circuit.F = 1.0
    source_circuit.calculate()

    # Calcul en cascade, de l'amont vers l'aval (mode DIRECT) : chaque
    # composant est raccordé APRÈS le calcul du précédent, car la connexion
    # copie l'état du port amont.
    clapet_circuit = CheckValve.Object()
    clapet_circuit.d_hyd = 0.05
    clapet_circuit.check_type = 'swing'
    Fluid_connect(clapet_circuit.Inlet, source_circuit.Outlet)
    clapet_circuit.calculate()

    # Vanne de réglage à 75 % (ouverture posée AVANT le calcul : set_opening
    # calculerait sur un port encore vide)
    vanne_circuit = GeneralValve.Object()
    vanne_circuit.Kvs = 20.0
    vanne_circuit.D_mm = 50
    vanne_circuit.ouverture = 0.75
    Fluid_connect(vanne_circuit.Inlet, clapet_circuit.Outlet)
    vanne_circuit.calculate()

    # Orifice
    orifice_circuit = Orifice.Object()
    orifice_circuit.D1 = 0.05
    orifice_circuit.d = 0.030
    orifice_circuit.L = 0.002
    orifice_circuit.orifice_type = 'thin'
    Fluid_connect(orifice_circuit.Inlet, vanne_circuit.Outlet)
    orifice_circuit.calculate()

    # Puits : reçoit la pression calculée (aucune pression imposée)
    sink = Sink.Object()
    Fluid_connect(sink.Inlet, orifice_circuit.Outlet)
    sink.calculate()

    print(f"Pression source            : {source_circuit.Pi_bar:.4f} bar")
    print(f"Après clapet anti-retour   : {clapet_circuit.Outlet.P/100000:.4f} bar ({clapet_circuit.delta_P/100000:.4f} bar perte)")
    print(f"Après vanne (75%)          : {vanne_circuit.Outlet.P/100000:.4f} bar ({vanne_circuit.delta_P/100000:.4f} bar perte)")
    print(f"Après orifice              : {orifice_circuit.Outlet.P/100000:.4f} bar ({orifice_circuit.delta_P/100000:.4f} bar perte)")
    print(f"Pression au puits          : {sink.Inlet.P/100000:.4f} bar")
    print()

    perte_totale = source_circuit.Pi_bar - sink.Inlet.P/100000
    somme = (clapet_circuit.delta_P + vanne_circuit.delta_P + orifice_circuit.delta_P) / 100000
    print(f"Perte de charge totale     : {perte_totale:.4f} bar ({perte_totale * 100000:.0f} Pa)")
    print(f"Somme des trois pertes     : {somme:.4f} bar")
    print(f"Débit circulant            : {source_circuit.F:.2f} kg/s")

    print("\n" + "=" * 70)
    print("FIN DES EXEMPLES")
    print("=" * 70)


if __name__ == "__main__":
    import sys
    try:  # ζ, Δ, → : une console Windows en cp1252 ne les encode pas
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    main()
