# -*- coding: utf-8 -*-
"""Reacteur d'equilibre chimique par minimisation de l'energie de Gibbs.

    Inlet  --->  |EQUILIBRE (T, P) ou (H, P)|  --->  Outlet

Equivalent du RGibbs des simulateurs de procedes : aucune reaction a ecrire,
seules les especes possibles sont donnees ; la composition de sortie minimise
G sous les bilans atomiques. Le calcul est DELEGUE a Cantera
(``Solution.equilibrate``), deja utilise par ``Combustion.Combustor_cantera`` ;
ce module n'ajoute que les ports, les bilans et les refus.

SOURCE DE LA METHODE : W. B. White, S. M. Johnson, G. B. Dantzig, *Chemical
Equilibrium in Complex Mixtures*, J. Chem. Phys. 28 (1958) 751-755
(`white_johnson_dantzig_1958`) -- critere (eq. 1, 4), exemple numerique
p. 753-755.

MODES
-----
* ``'TP'`` : temperature de sortie imposee (``T_out_K``), puissance echangee
  Q = F (h_out - h_in) publiee ;
* ``'HP'`` : adiabatique, la temperature de l'alimentation est lue sur
  ``Inlet.T`` ; T de sortie publiee.

DONNEES THERMODYNAMIQUES : celles de la ``Solution`` Cantera -- par defaut le
mecanisme ``gri30.yaml`` (choix de jeu de donnees, comme ``Combustor_cantera``),
ou toute ``Solution`` fournie (``solution=``). ``species`` restreint la liste
des produits possibles. Les enthalpies des ports sont celles de Cantera
(J/kg, sa reference) : un port de composition les porte comme donnee.

REFUS (exceptions nommees) : espece inconnue de la Solution, mode inconnu,
T de sortie ou T d'alimentation manquante, debit ou pression absents,
composition non molaire.

VALIDATION (test/ThermodynamicCycles/GibbsReactor/test_reacteur_gibbs.py, 2026-12-01)
-----------------------------------------------------------------------------------
* White, Johnson & Dantzig 1958, exemple p. 753-755 (1/2 N2H4 + 1/2 O2,
  3500 K, 750 psi, 10 especes) : avec les F0/RT de leur Table I, la
  composition de leur Table III (derniere colonne) est retrouvee a 1e-4 mol
  pres pour les 10 especes ;
* meme cas avec les donnees NASA de ``gri30.yaml`` : H2O et N2 a 0,6 % des
  valeurs de 1958, mineures jusqu'a 8 % (O), N atomique 1,4e-3 -> 3e-5
  (donnees NBS 1947 de N differentes) -- ecart de DONNEES, DOCUMENTE ;
* bilans atomiques fermes a 1e-10 ; mode HP : enthalpie conservee a 1e-6.
"""
from __future__ import annotations

try:
    import cantera as ct
except ImportError as _erreur:  # pragma: no cover - depend de l'environnement
    ct = None
    _CANTERA_IMPORT_ERROR = _erreur
else:
    _CANTERA_IMPORT_ERROR = None

from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.References import cite

CITATION = cite('white_johnson_dantzig_1958', page='751-755')
MODES = ('TP', 'HP')


class GibbsReactorError(ValueError):
    """Specification du reacteur de Gibbs incoherente ou incomplete."""


class Object:
    INTERFACE = {
        'titre': 'Réacteur à équilibre de Gibbs',
        'entrees': ['Inlet'], 'sorties': ['Outlet'],
        'parametres': [
            {'k': 'T_out_K', 'l': 'Température de sortie (mode TP)', 'u': 'K', 'defaut': 1073.15},
        ],
        'choix': [
            {'k': 'mode', 'l': 'Mode', 'options': ['TP', 'HP'], 'defaut': 'TP'},
        ],
        'resultats': [
            {'k': 'Q_W', 'l': 'Puissance à fournir (mode TP)', 'u': 'W'},
            {'k': 'T_eq_K', 'l': "Température d'équilibre", 'u': 'K'},
            {'k': 'composition_out', 'l': "Fractions molaires à l'équilibre", 'u': '-'},
            {'k': 'element_balance_error', 'l': 'Erreur du bilan atomique', 'u': '-'},
        ],
    }

    def __init__(self, solution=None, mechanism='gri30.yaml', species=None):
        if ct is None:
            raise ImportError(
                "GibbsReactor exige le paquet optionnel `cantera` "
                "(pip install cantera). Cause : %s" % (_CANTERA_IMPORT_ERROR,))
        self.Timestamp = None
        self.Inlet = FluidPort()
        self.Outlet = FluidPort()
        if solution is None:
            solution = ct.Solution(mechanism)
        if species is not None:
            connues = set(solution.species_names)
            inconnues = [s for s in species if s not in connues]
            if inconnues:
                raise GibbsReactorError("especes inconnues de la Solution : %s"
                                        % ", ".join(inconnues))
            solution = ct.Solution(thermo='ideal-gas', species=[
                solution.species(s) for s in species])
        self.gas = solution
        self.mode = None               # 'TP' ou 'HP' (sans defaut)
        self.T_out_K = None            # requis en mode TP
        # resultats
        self.Q_W = None                # puissance a fournir (> 0) en mode TP
        self.T_eq_K = None
        self.composition_out = None    # fractions molaires a l'equilibre
        self.element_balance_error = None
        self.df = None

    def _alimentation(self):
        comp = getattr(self.Inlet, 'composition', None)
        if not comp or getattr(self.Inlet, 'composition_basis', None) != 'mole':
            raise GibbsReactorError(
                "l'alimentation doit porter une composition MOLAIRE "
                "(Inlet.set_composition(..., basis='mole'))")
        inconnues = [s for s in comp if s not in self.gas.species_names]
        if inconnues:
            raise GibbsReactorError("especes d'alimentation inconnues : %s"
                                    % ", ".join(inconnues))
        return comp

    def calculate(self):
        if self.mode not in MODES:
            raise GibbsReactorError("mode %r ; choisir 'TP' ou 'HP'" % (self.mode,))
        comp = self._alimentation()
        P, F = self.Inlet.P, self.Inlet.F
        if P is None or P <= 0 or F is None or F <= 0:
            raise GibbsReactorError("pression et debit d'alimentation requis")
        gas = self.gas
        T_in = self.Inlet.T
        if self.mode == 'HP' and T_in is None:
            raise GibbsReactorError("mode HP : Inlet.T requis (temperature d'alimentation)")
        if self.mode == 'TP' and self.T_out_K is None:
            raise GibbsReactorError("mode TP : T_out_K requis")

        gas.TPX = (T_in if T_in is not None else self.T_out_K), P, comp
        h_in = gas.enthalpy_mass
        atomes_in = [gas.elemental_mass_fraction(e) for e in gas.element_names]
        if self.mode == 'TP':
            gas.TP = self.T_out_K, P
            gas.equilibrate('TP')
        else:
            gas.equilibrate('HP')
        atomes_out = [gas.elemental_mass_fraction(e) for e in gas.element_names]
        self.element_balance_error = max(abs(a - b) for a, b in zip(atomes_in, atomes_out))
        self.T_eq_K = gas.T
        self.Q_W = F * (gas.enthalpy_mass - h_in)
        self.composition_out = {s: float(x) for s, x in
                                zip(gas.species_names, gas.X) if x > 0}

        port = self.Outlet
        port.callback = None
        port.set_composition(self.composition_out, basis='mole', P=P, F=F)
        port.T = gas.T
        port.h = gas.enthalpy_mass
        return self
