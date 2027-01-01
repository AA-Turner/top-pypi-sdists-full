"""Bilan exergetique d'un composant (ControlRegion) et d'une installation.

Le module repose sur UNE convention, tenue de bout en bout :

    tout terme de transfert d'exergie est compte POSITIF QUAND IL ENTRE
    dans la region de controle.

Le bilan de Kotas (eq. 3.9) pour un systeme ouvert en regime permanent

    E_i + E_Q = E_e + W_x + I

devient alors une simple somme :

    I = somme de tous les termes signes

L'irreversibilite n'est plus une equation a poser mais une consequence :
tout ce qui entre et ne ressort pas a ete detruit. Le second principe impose
I >= 0 (Kotas eq. 3.36) ; une valeur negative signale une donnee incoherente,
jamais une machine miraculeuse -- et le composant le refuse.

Rendement exergetique (rendement rationnel psi)
-----------------------------------------------
Kotas eq. 3.38 :   psi = somme(E_sortie utile) / somme(E_entree necessaire)
Kotas eq. 3.39 :   psi = 1 - I / somme(E_entree)

psi ne se DEDUIT PAS du bilan. Kotas est explicite (p.73) : les transferts
d'exergie doivent etre repartis entre "la sortie DESIREE du procede" et
"l'entree NECESSAIRE", et cette repartition depend de l'INTENTION du
concepteur, pas de la thermodynamique. Le meme detendeur est une perte pure
dans un reseau de vapeur et un organe utile dans un cycle frigorifique.

C'est pourquoi `set_product()` est obligatoire avant d'obtenir psi. Le
composant ne devine pas ce que l'utilisateur cherche a produire. Kotas
ajoute (p.112) qu'un procede PUREMENT DISSIPATIF -- un laminage de reglage,
une perte de charge -- n'a tout simplement pas de rendement rationnel : il
n'a aucune sortie utile. Dans ce cas on ne force pas un chiffre, on utilise
les irreversibilites relatives (eq. 3.43).

Sources
-------
    T. J. KOTAS, "The Exergy Method of Thermal Plant Analysis", 1995 :
    ch.3.2 p.63 (bilan), ch.3.4 p.72-75 (rendement rationnel, defaut
    d'efficacite), ch.3.5 p.84 (representation picturale), ch.4.2 p.115
    (cas du compresseur adiabatique).
    -> cle registre : 'kotas_1995'
"""

import pandas as pd

from ThermodynamicCycles.Exergy.Exergy import (
    Environment, stream_exergy, exergy_of_heat, carnot_factor,
    irreversibility_gouy_stodola,
)


class ExergyBalanceError(ValueError):
    """Bilan exergetique incoherent ou incomplet."""


class _Term:
    """Un transfert d'exergie, compte positif quand il ENTRE."""

    __slots__ = ('name', 'value', 'kind', 'detail')

    def __init__(self, name, value, kind, detail=None):
        self.name = name
        self.value = float(value)
        self.kind = kind
        self.detail = detail or {}

    def __repr__(self):
        return f"<{self.kind} {self.name}: {self.value:+.1f} W>"


class ControlRegion:
    """Bilan exergetique d'une region de controle (un composant).

    Example
    -------
    >>> from ThermodynamicCycles.Exergy import Environment, ControlRegion
    >>> env = Environment(T0=283.15)
    >>> cr = ControlRegion('compresseur', env)
    >>> cr.add_inlet(compresseur.Inlet)
    >>> cr.add_outlet(compresseur.Outlet)
    >>> cr.add_work_input(compresseur.P_ext, 'arbre')
    >>> cr.set_product(['out', 'in'])      # la HAUSSE d'exergie du flux
    >>> cr.calculate()
    >>> print(cr.I, cr.psi)

    Notes
    -----
    Pour un echangeur, le "produit" est la VARIATION d'exergie d'un flux :
    on declare donc la PAIRE (entree, sortie) du flux utile. Kotas p.73
    admet explicitement ce cas -- "or *change* of exergy of a stream of
    matter passing through a control region, eg in heat exchangers".

    VALIDATION (test/Reference/test_vb135_exergy.py ; calculé / publié)
    -------------------------------------------------------------------
    - Turbine à vapeur avec pertes : Thirumaleshwar, *Basic Thermodynamics
      Software Solutions, Part IV*, 2014, Prob. 8.11, p. 58-61 : travail
      4306,0 / 4304 kW, réversible 5071,8 / 5071 kW, psi 0,8490 / 0,8488,
      exergie détruite 765,8 / 766,9 kW.
    - Condenseur : même ouvrage, Prob. 8.26, p. 140-145 : 180,3 / 181,75 kW
      (-0,8 %).
    - Turbine et compresseur à gaz parfait : Winterbone, *Advanced
      Thermodynamics for Engineers*, 1997, Example 4 et 5, p. 22-25 (PDF
      39-42) : I = 37,2 / 36,9 et 23,4 / 24,0 kJ/kg ; l'écart vient des
      arrondis intermédiaires du livre (avec eux : <= 0,2 %). Les termes
      passent par `add_exergy_term` (cp constant).
    - Mélangeur adiabatique : Demirel, *Energy*, Springer 2016, Example 5.2,
      p. 160 (PDF 184) : 365,9 / 362,5 kW (+0,9 %).
    - Compresseur et détendeur R134a : Dincer, *Refrigeration Systems and
      Applications*, 2003, Example 4.2, p. 250 (PDF 263) : 4,0 / 4,0 et
      1,21 / 1,21 kW, avec les h et s imprimés.
      ÉCART DE L'OUVRAGE : son condenseur (2,15 kW) a une irréversibilité
      NÉGATIVE, que la région refuse. s3 = 1,851 kJ/kg.K est faux (1,808 à
      1681,8 kPa et 90 °C) ; corrigé, I = +0,39 kW.
    - Rendement exergétique d'un cycle moteur (chaleur reçue à la température de la source chaude,
      travail fourni) : F. Meunier, *Aide-mémoire Thermodynamique de l'ingénieur*, 2e éd., Dunod 2009,
      éq. 5.12 p. 161, ambiance à 313 K : Rankine 40/300 °C 0,827 / 0,826 (p. 162) ; Hirn à 500 °C
      0,681 / 0,68 (p. 170). Cycle à contre-pression (cogénération, éq. 5.20 p. 180, ambiance à 300 K,
      p. 182) : 0,649 / 0,65 avec les facteurs de Carnot imprimés.
      ÉCART DE L'OUVRAGE : le facteur de Carnot de la source froide y est imprimé 0,23 ; à 152 °C
      (condensation à 5 bar, tableau 5.4) il vaut 0,294 et le rendement exergétique 0,731.
      Test : test/Reference/test_vb177_detentes_exergie_meunier.py (25/12/2026, VB177).
    """

    INTERFACE = {'titre': 'Bilan exergétique d’une région de contrôle', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'name', 'l': 'Nom de la région', 'u': '', 'defaut': 'region'}], 'choix': [], 'resultats': [{'k': 'E_in', 'l': 'Exergie entrante', 'u': 'W'}, {'k': 'E_out', 'l': 'Exergie sortante', 'u': 'W'}, {'k': 'I', 'l': 'Irréversibilité', 'u': 'W'}, {'k': 'psi', 'l': 'Rendement rationnel', 'u': ''}, {'k': 'E_product', 'l': 'Exergie du produit', 'u': 'W'}, {'k': 'E_fuel', 'l': 'Exergie du combustible', 'u': 'W'}]}

    def __init__(self, name='region', env=None):
        self.name = name
        self.env = env if env is not None else Environment()
        self.terms = []
        self._product_names = None

        # Sorties
        self.E_in = None       # somme des termes entrants (W)
        self.E_out = None      # somme des termes sortants (W)
        self.I = None          # irreversibilite (W)
        self.psi = None        # rendement rationnel (-)
        self.E_product = None  # exergie de la sortie utile (W)
        self.E_fuel = None     # exergie de l'entree necessaire (W)
        self.df = None

    # -- declaration des transferts ---------------------------------------
    def _add(self, term):
        if any(t.name == term.name for t in self.terms):
            raise ExergyBalanceError(
                f"terme '{term.name}' deja declare dans '{self.name}'. Les "
                f"noms servent a designer le produit : ils doivent etre "
                f"uniques.")
        self.terms.append(term)
        return term

    def add_inlet(self, port, name='in'):
        """Flux de matiere entrant. Exergie comptee POSITIVE."""
        e = stream_exergy(port, self.env)
        return self._add(_Term(name, +e, 'stream_in',
                               {'fluid': port.fluid, 'F': port.F,
                                'P': port.P, 'h': port.h}))

    def add_outlet(self, port, name='out'):
        """Flux de matiere sortant. Exergie comptee NEGATIVE."""
        e = stream_exergy(port, self.env)
        return self._add(_Term(name, -e, 'stream_out',
                               {'fluid': port.fluid, 'F': port.F,
                                'P': port.P, 'h': port.h}))

    def add_heat(self, Q_dot, T, name='Q'):
        """Transfert thermique (Kotas eq. 3.12).

        Q_dot > 0 = chaleur ENTRANT dans la region.
        T = None : echange avec l'ambiance -> exergie transferee nulle.
        """
        e = exergy_of_heat(Q_dot, T, self.env)
        cf = None if T is None else carnot_factor(T, self.env)
        return self._add(_Term(name, e, 'heat',
                               {'Q_dot': Q_dot, 'T': T, 'carnot': cf}))

    def add_work_input(self, W_dot, name='W_in'):
        """Travail RECU (arbre, electrique). W_dot >= 0, integralement exergie."""
        if W_dot < 0:
            raise ExergyBalanceError(
                f"add_work_input attend une puissance positive (recu "
                f"{W_dot}). Un travail fourni se declare avec "
                f"add_work_output : la convention de signe est portee par "
                f"le nom de la methode, pas par celui de la valeur.")
        return self._add(_Term(name, +float(W_dot), 'work_in'))

    def add_work_output(self, W_dot, name='W_out'):
        """Travail FOURNI. W_dot >= 0, integralement exergie."""
        if W_dot < 0:
            raise ExergyBalanceError(
                f"add_work_output attend une puissance positive (recu "
                f"{W_dot}). Voir add_work_input.")
        return self._add(_Term(name, -float(W_dot), 'work_out'))

    def add_exergy_term(self, name, value, source=None):
        """Terme d'exergie apporte de l'exterieur du module.

        Unique porte d'entree pour ce que Exergy.py ne sait pas calculer :
        exergie CHIMIQUE d'un combustible, exergie de rayonnement, exergie
        d'un flux a composition variable. La convention reste la meme :
        `value` > 0 = entre dans la region.

        `source` est la reference bibliographique de la valeur. Elle n'est
        pas verifiee, mais elle est conservee dans le tableau de resultats :
        un terme exergetique sans provenance est une valeur inventee, et il
        doit rester visible comme telle.
        """
        return self._add(_Term(name, value, 'external', {'source': source}))

    # -- produit / combustible --------------------------------------------
    def set_product(self, names):
        """Declare quels termes constituent la SORTIE UTILE.

        `names` est une liste de noms de termes deja declares. Tous les
        autres termes forment, par difference, l'entree necessaire
        (Kotas p.73 : il ne peut exister aucun terme du bilan qui ne soit ni
        dans l'entree ni dans la sortie).

        Pour la variation d'exergie d'un flux traversant (echangeur), donner
        la PAIRE : ['froid_in', 'froid_out'].
        """
        if isinstance(names, str):
            names = [names]
        connus = {t.name for t in self.terms}
        inconnus = [n for n in names if n not in connus]
        if inconnus:
            raise ExergyBalanceError(
                f"termes inconnus dans set_product : {inconnus}. "
                f"Termes declares : {sorted(connus)}")
        self._product_names = list(names)
        return self

    # -- calcul ------------------------------------------------------------
    def calculate(self, tol_rel=1e-8):
        if not self.terms:
            raise ExergyBalanceError(
                f"region '{self.name}' vide : aucun transfert declare.")

        self.E_in = sum(t.value for t in self.terms if t.value > 0)
        self.E_out = -sum(t.value for t in self.terms if t.value < 0)
        self.I = self.E_in - self.E_out

        echelle = max(self.E_in, self.E_out, 1.0)
        if self.I < -tol_rel * echelle:
            raise ExergyBalanceError(
                f"region '{self.name}' : irreversibilite NEGATIVE "
                f"(I = {self.I:.4g} W). Le second principe l'interdit "
                f"(Kotas eq. 3.36) ; il ne s'agit donc pas d'un resultat "
                f"mais d'une incoherence de donnees -- debit manquant, "
                f"terme oublie, ou signe de puissance inverse.")
        if self.I < 0:
            self.I = 0.0  # residu numerique sous la tolerance

        if self._product_names is not None:
            noms = set(self._product_names)
            self.E_product = -sum(t.value for t in self.terms
                                  if t.name in noms)
            self.E_fuel = sum(t.value for t in self.terms
                              if t.name not in noms)
            if self.E_product <= 0:
                raise ExergyBalanceError(
                    f"region '{self.name}' : le produit declare "
                    f"{sorted(noms)} a une exergie nette de "
                    f"{self.E_product:.4g} W, donc nulle ou entrante. Ce "
                    f"n'est pas une sortie utile. Soit la declaration est "
                    f"a revoir, soit le procede est purement dissipatif et "
                    f"n'a pas de rendement rationnel (Kotas p.112).")
            if self.E_fuel <= 0:
                raise ExergyBalanceError(
                    f"region '{self.name}' : l'entree necessaire vaut "
                    f"{self.E_fuel:.4g} W. Tout a ete declare comme produit.")
            self.psi = self.E_product / self.E_fuel

        self._build_df()
        return self

    def rational_efficiency(self):
        """psi (Kotas eq. 3.38). Exige set_product() -- et explique pourquoi."""
        if self.psi is None:
            raise ExergyBalanceError(
                f"region '{self.name}' : rendement rationnel indisponible. "
                f"psi n'est pas une consequence du bilan mais une DECISION : "
                f"il faut declarer, via set_product(), quels transferts "
                f"constituent la sortie desiree (Kotas p.73). Si le procede "
                f"est purement dissipatif -- laminage de reglage, perte de "
                f"charge -- il n'a pas de rendement rationnel du tout "
                f"(Kotas p.112) : utiliser l'irreversibilite I et les "
                f"irreversibilites relatives de PlantExergyAnalysis.")
        return self.psi

    def check_gouy_stodola(self, S_gen_dot, rtol=1e-3):
        """Confronte I du bilan a I = T0.S_gen (Gouy-Stodola).

        Deux chemins independants vers la meme grandeur. Retourne l'ecart
        relatif ; leve si les deux divergent au-dela de `rtol`.
        """
        if self.I is None:
            raise ExergyBalanceError("appeler calculate() d'abord.")
        I_gs = irreversibility_gouy_stodola(S_gen_dot, self.env)
        echelle = max(abs(self.I), abs(I_gs), 1.0)
        ecart = (self.I - I_gs) / echelle
        if abs(ecart) > rtol:
            raise ExergyBalanceError(
                f"region '{self.name}' : le bilan d'exergie donne "
                f"I = {self.I:.6g} W, Gouy-Stodola donne {I_gs:.6g} W "
                f"(ecart {ecart:.2%}). Les deux voies devant coincider, "
                f"l'ecart designe une donnee fausse.")
        return ecart

    def _build_df(self):
        lignes = []
        for t in self.terms:
            lignes.append({
                'region': self.name,
                'terme': t.name,
                'type': t.kind,
                'E_W': t.value,
                'sens': 'entrant' if t.value > 0 else
                        ('sortant' if t.value < 0 else 'nul'),
                'produit': (self._product_names is not None
                            and t.name in self._product_names),
                'T_K': t.detail.get('T'),
                'carnot': t.detail.get('carnot'),
                'source': t.detail.get('source'),
            })
        self.df = pd.DataFrame(lignes)

    def summary(self):
        """Une ligne de synthese, pour PlantExergyAnalysis."""
        return {
            'region': self.name,
            'E_in_W': self.E_in,
            'E_out_W': self.E_out,
            'I_W': self.I,
            'E_product_W': self.E_product,
            'E_fuel_W': self.E_fuel,
            'psi': self.psi,
        }

    def __repr__(self):
        if self.I is None:
            return f"<ControlRegion '{self.name}' (non calculee)>"
        psi = 'n/d' if self.psi is None else f"{self.psi:.3f}"
        return (f"<ControlRegion '{self.name}': I={self.I:.1f} W, "
                f"psi={psi}>")


class PlantExergyAnalysis:
    """Bilan exergetique d'une installation multi-composants.

    Deux lectures, selon que l'installation a ou non une sortie utile
    exprimable en exergie.

    1. AVEC sortie utile (plant_fuel connu) -- Kotas eq. 3.41-3.42 :

           delta_i = I_i / somme(E_entree installation)      (defaut d'efficacite)
           1 = psi + delta_1 + delta_2 + ... + delta_N

       Chaque composant recoit ainsi la part du combustible TOTAL qu'il
       gaspille. C'est la lecture qui hierarchise les travaux : un composant
       a faible psi mais faible debit pese moins qu'un composant mediocre
       place sur le flux principal.

    2. SANS sortie utile -- Kotas eq. 3.43 :

           1 = I_1/I + I_2/I + ... + I_N/I         (irreversibilites relatives)

       Kotas la recommande explicitement pour les installations "which have
       no useful output expressible in terms of exergy, eg a drying plant".
       Elle est toujours disponible, elle ne demande aucune declaration.

    VALIDATION (test/Reference/test_vb135_exergy.py ; calculé / publié)
    -------------------------------------------------------------------
    - Groupe froid NH3 et saumure : Kotas 1995, § 5.4, table 5.5,
      p. 191-195 (PDF 107-109). I en kW : compresseur et moteur 12,29 / 12,17,
      condenseur 5,43 / 5,44, détendeur 1,14 / 1,15, évaporateur 2,26 / 2,41,
      chambre 1,88 / 1,87 ; psi 0,238 / 0,238. Le livre lit ses exergies sur
      un diagramme, d'où les 0,15 kW de l'évaporateur.
    - Frigopompe NH3 biétagée : Borel et Favrat 2011, tableaux 14.7 et 14.8,
      p. 749-751 (PDF 756-758). Pertes en % de 116,26 kW : aspiration
      2,3 / 2,4, compresseurs 4,9 / 5,2 et 18,5 / 18,5, condenseur 15,7 / 15,5,
      détendeurs 4,3 / 4,3 et 1,0 / 1,0, évaporateur 9,4 / 9,4, transmetteur
      2,6 / 2,2, réseau d'eau 9,9 / 10,2, chambre 1,1 / 1,1 ;
      psi 30,2 / 30,2 %. Les puissances électriques sont celles du tableau.
    - Cogénération vapeur au méthane : de Oliveira 2013, tables 2.6 et 2.7,
      p. 44-47 (PDF 56-59) : exergie au procédé 4290 / 4288 kW, psi
      24,6 / 25 %. L'exergie du méthane (836 420 kJ/kmol) vient de Kotas 1980,
      Example 1, p. 111 : l'ouvrage ne l'imprime pas dans ces pages.
    """

    INTERFACE = {'titre': 'Analyse exergétique d’une installation', 'entrees': [], 'sorties': [], 'parametres': [{'k': 'name', 'l': 'Nom de l’installation', 'u': '', 'defaut': 'installation'}, {'k': 'plant_fuel', 'l': 'Exergie entrant dans l’installation', 'u': 'W', 'defaut': None}], 'choix': [], 'resultats': [{'k': 'I_total', 'l': 'Irréversibilité totale', 'u': 'W'}, {'k': 'psi', 'l': 'Rendement rationnel', 'u': ''}]}

    def __init__(self, name='installation', env=None, plant_fuel=None):
        self.name = name
        self.env = env if env is not None else Environment()
        self.regions = []
        self.plant_fuel = plant_fuel   # exergie entrant dans l'installation (W)

        self.I_total = None
        self.psi = None
        self.df = None

    def add_region(self, region):
        if region.env is not self.env:
            raise ExergyBalanceError(
                f"la region '{region.name}' utilise une autre ambiance "
                f"({region.env}) que l'installation ({self.env}). Comparer "
                f"des exergies calculees sur deux etats morts differents "
                f"n'a pas de sens.")
        self.regions.append(region)
        return self

    def set_plant_fuel(self, E_fuel_W):
        """Exergie totale entrant dans l'installation (Kotas : somme dE_IN)."""
        if E_fuel_W <= 0:
            raise ExergyBalanceError(
                f"le combustible exergetique de l'installation doit etre "
                f"positif (recu {E_fuel_W}).")
        self.plant_fuel = float(E_fuel_W)
        return self

    def calculate(self):
        if not self.regions:
            raise ExergyBalanceError(
                f"'{self.name}' : aucune region declaree.")
        for r in self.regions:
            if r.I is None:
                r.calculate()

        self.I_total = sum(r.I for r in self.regions)

        lignes = []
        for r in self.regions:
            ligne = r.summary()
            ligne['I_relative'] = (r.I / self.I_total
                                   if self.I_total > 0 else None)
            ligne['delta'] = (r.I / self.plant_fuel
                              if self.plant_fuel else None)
            lignes.append(ligne)
        self.df = pd.DataFrame(lignes)

        if self.plant_fuel:
            somme_delta = self.df['delta'].sum()
            self.psi = 1.0 - somme_delta
            if self.psi < 0:
                raise ExergyBalanceError(
                    f"'{self.name}' : la somme des defauts d'efficacite "
                    f"vaut {somme_delta:.3f} > 1, donc les composants "
                    f"detruisent plus d'exergie que l'installation n'en "
                    f"recoit. Le combustible declare "
                    f"({self.plant_fuel:.4g} W) est trop faible ou une "
                    f"region est comptee deux fois.")
        return self

    def plot_grassmann(self, savefig=None, ax=None):
        """Representation picturale du bilan (Kotas ch.3.5, eq. 3.42).

        Barre unitaire decomposee en psi et en defauts d'efficacite : la
        largeur de chaque segment EST la part du combustible que le composant
        gaspille. Si le combustible de l'installation n'a pas ete declare, on
        trace les irreversibilites relatives (eq. 3.43), qui somment aussi a 1
        mais se lisent "part de la destruction totale" et non "part du
        combustible".
        """
        import matplotlib.pyplot as plt

        if self.df is None:
            self.calculate()

        base_delta = self.plant_fuel is not None
        cle = 'delta' if base_delta else 'I_relative'
        parts = [(r['region'], r[cle]) for _, r in self.df.iterrows()]
        if base_delta:
            parts.insert(0, ('psi (utile)', self.psi))
            titre = (f"{self.name} - bilan exergetique (Kotas eq. 3.42)\n"
                     f"1 = psi + somme(delta_i),  T0 = "
                     f"{self.env.T0_degC:.1f} degC")
            xlabel = "fraction du combustible exergetique"
        else:
            titre = (f"{self.name} - irreversibilites relatives "
                     f"(Kotas eq. 3.43)\nT0 = {self.env.T0_degC:.1f} degC")
            xlabel = "fraction de l'exergie totale detruite"

        # Le vert designe la seule chose utile : psi. En mode
        # irreversibilites relatives il n'y a AUCUNE part utile a montrer,
        # donc pas de vert -- tous les segments sont de la destruction.
        destruction = [
            '#c62828', '#e65100', '#f9a825', '#6a1b9a', '#1565c0',
            '#00838f', '#4e342e', '#ad1457', '#33691e', '#37474f',
        ] * 4
        couleurs = (['#2e7d32'] + destruction) if base_delta else destruction

        cree = ax is None
        if cree:
            _, ax = plt.subplots(figsize=(10, 2.6))
        gauche = 0.0
        for i, (label, part) in enumerate(parts):
            if part is None:
                continue
            ax.barh(0, part, left=gauche, color=couleurs[i % len(couleurs)],
                    edgecolor='white', linewidth=1.2)
            if part > 0.04:
                ax.text(gauche + part / 2, 0, f"{label}\n{part:.1%}",
                        ha='center', va='center', fontsize=8, color='white')
            gauche += part

        ax.set_xlim(0, max(1.0, gauche))
        ax.set_yticks([])
        ax.set_xlabel(xlabel)
        ax.set_title(titre, fontsize=10)
        ax.spines[['top', 'right', 'left']].set_visible(False)
        if cree:
            plt.tight_layout()
        if savefig:
            plt.savefig(savefig, dpi=150, bbox_inches='tight')
        return ax

    def __repr__(self):
        if self.I_total is None:
            return f"<PlantExergyAnalysis '{self.name}' (non calculee)>"
        psi = 'n/d' if self.psi is None else f"{self.psi:.3f}"
        return (f"<PlantExergyAnalysis '{self.name}': "
                f"{len(self.regions)} regions, I={self.I_total:.1f} W, "
                f"psi={psi}>")
