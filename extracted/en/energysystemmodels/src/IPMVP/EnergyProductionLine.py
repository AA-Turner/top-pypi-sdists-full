# -*- coding: utf-8 -*-
"""Droite énergie-production : consommation d'un site expliquée par une ou plusieurs variables.

E = b + a1·X1 + a2·X2 + … ajustée sur la période de référence, puis comparée à la consommation réelle de
toute la série (CUSUM). Le calcul est celui de ``IPMVP.IPMVP`` : ``regression_model`` (pentes, constante, R²,
CV(RMSE), t, verdict de conformité), ``cusum`` et ``incertitude_savings``. Cette classe prépare les données,
refuse celles qui ne permettent pas d'ajuster et dit ce que le résultat autorise à conclure :

* le talon n'est annoncé que si le modèle est conforme ET la constante positive ; sinon ``base_load`` vaut
  None et ``message`` dit pourquoi. La constante brute reste lisible dans ``intercept`` ;
* l'économie de la période de suivi (modèle moins réel) n'est annoncée, avec sa précision, que si le modèle
  est conforme.

Le verdict porte sur R² et CV(RMSE) non arrondis (``conformite_sur_valeurs_arrondies=False``) : les seuils
appliqués sont ceux annoncés, 0,75 et 0,20.

SOURCE (``references()``) : celles de ``IPMVP.IPMVP`` ; Beggs 2002, § 4.5 et 4.6, p. 63-71, pour la droite et
le CUSUM.

VALIDATION (test/Reference/test_vb151_droite_rentabilite_actions.py), Beggs 2002, Example 4.4 et Table 4.9,
    p. 68-70, calculé / publié : pente 427,157 / 427,16 kWh par degré-jour ; constante 7 744,71 / 7 744,7 kWh ;
    CUSUM des 44 mois à 1 kWh près, final −68 910 / −68 910 kWh. La précision de l'économie n'est pas publiée.
    Desai 2015, p. 67 à 71 du PDF (test/Reference/test_vb164_desai_electricite.py) : tableau 2.4, 0,9572 et 20,277, R² 0,9049,
    retrouvés ; Example 2.3, 0,5651 et 216,69 retrouvés, CUSUM final −647,3 / −643,5 (publié avec la droite arrondie).
    Plusieurs variables : aucun cas publié ; une scène rejoue le corrigé DROITEREG d'un site industriel (36 mois,
    trois variables, R² 0,6179, modèle non conforme).

UNITÉS : ``energy_unit`` est un libellé, repris dans les textes ; aucune conversion n'est faite.

LIMITES : modèle linéaire, mois supposés indépendants (l'autocorrélation des résidus n'est pas testée) ;
aucune valeur aberrante n'est retirée ; la précision de l'économie est celle d'``incertitude_savings`` avec
l'erreur sur les coefficients. Un modèle conforme montre une corrélation, pas une cause.
"""
import math

from ThermodynamicCycles.results_frame import build_df, vider_si_refus


class EnergyProductionLineError(ValueError):
    """Données qui ne permettent pas d'ajuster ou d'interpréter la droite."""


def references():
    """Citations du modèle (vérifiées à l'appel)."""
    from IPMVP.IPMVP import references as citations_ipmvp
    from ThermodynamicCycles.References import cite
    return citations_ipmvp() + (
        cite('beggs_2002', chapter='4', page='68-70', note='§ 4.6, Example 4.4 et Table 4.9 : droite et CUSUM'),)


def _fr(valeur, chiffres=6):
    """Nombre pour un message : virgule décimale."""
    return ('%.*g' % (chiffres, valeur)).replace('.', ',')


def _serie(nom, valeurs):
    if isinstance(valeurs, (str, bytes, dict)) or not hasattr(valeurs, '__iter__'):
        raise EnergyProductionLineError("%s : une liste de nombres est attendue" % nom)
    try:
        serie = [float(v) for v in valeurs]
    except (TypeError, ValueError):
        raise EnergyProductionLineError("%s : valeur manquante ou non numérique" % nom) from None
    if not serie or not all(math.isfinite(v) for v in serie):
        raise EnergyProductionLineError("%s : série vide, valeur manquante ou infinie" % nom)
    return serie


class Object:
    INTERFACE = {
        'titre': 'Droite énergie-production', 'entrees': [], 'sorties': [],
        'parametres': [
            {'k': 'energy', 'l': 'Consommations [liste, une par période]', 'u': 'énergie', 'defaut': None},
            {'k': 'variables', 'l': "Variables {'nom': [liste], …} ou [liste]", 'u': '', 'defaut': None},
            {'k': 'baseline_count', 'l': 'Périodes de référence, en tête de série (vide = toutes)', 'u': '',
             'defaut': None},
            {'k': 'production', 'l': 'Production totale [liste] (vide = variable unique)', 'u': '', 'defaut': None},
            {'k': 'imposed_intercept', 'l': 'Constante imposée (vide = estimée)', 'u': 'énergie', 'defaut': None},
            {'k': 'energy_unit', 'l': "Unité d'énergie (libellé)", 'u': '', 'defaut': ''},
            {'k': 'confidence', 'l': "Niveau de confiance de l'économie", 'u': '', 'defaut': 0.8}],
        'choix': [],
        'resultats': [
            {'k': 'verdict', 'l': 'Conformité du modèle', 'u': ''},
            {'k': 'equation', 'l': 'Droite', 'u': ''},
            {'k': 'slope', 'l': 'Pente (première variable)', 'u': 'énergie/unité'},
            {'k': 'intercept', 'l': 'Constante de la droite', 'u': 'énergie'},
            {'k': 'base_load', 'l': 'Talon par période', 'u': 'énergie'},
            {'k': 'R2', 'l': 'R²', 'u': ''},
            {'k': 'CV_RMSE', 'l': 'CV(RMSE)', 'u': ''},
            {'k': 'RMSE', 'l': 'Écart-type résiduel', 'u': 'énergie'},
            {'k': 't_values', 'l': 't de Student', 'u': ''},
            {'k': 'specific_consumption', 'l': 'Consommation spécifique moyenne', 'u': 'énergie/unité'},
            {'k': 'cusum_final', 'l': 'CUSUM final (réel − modèle)', 'u': 'énergie'},
            {'k': 'cusum_max', 'l': 'CUSUM maximal', 'u': 'énergie'},
            {'k': 'cusum_max_period', 'l': 'Rang du CUSUM maximal', 'u': ''},
            {'k': 'savings', 'l': 'Économie de la période de suivi', 'u': 'énergie'},
            {'k': 'savings_uncertainty', 'l': "Précision de l'économie (±)", 'u': 'énergie'},
            {'k': 'message', 'l': 'À retenir', 'u': ''}]}

    def __init__(self):
        self.Timestamp = None
        self.energy = self.variables = self.baseline_count = self.production = self.imposed_intercept = None
        self.confidence, self.energy_unit = 0.8, ''
        #: pentes et t par variable ; tableau par période (réel, modèle, écart, CUSUM, consommation spécifique)
        self.slopes = self.t_by_variable = self.series = None
        self.df = []

    def _donnees(self):
        """Consommations, noms, variables, nombre de périodes de référence et production, contrôlés."""
        if self.energy is None or self.variables is None:
            raise EnergyProductionLineError("consommations et variables explicatives sont obligatoires")
        y = _serie('Consommations', self.energy)
        if min(y) < 0 or sum(y) <= 0:
            raise EnergyProductionLineError('Consommations : valeur négative, ou série entièrement nulle')
        variables = self.variables if isinstance(self.variables, dict) else {'X': self.variables}
        if not variables:
            raise EnergyProductionLineError('aucune variable explicative')
        colonnes = {str(nom): _serie('Variable « %s »' % nom, v) for nom, v in variables.items()}
        if self.production is not None:
            production = _serie('Production', self.production)
        else:
            production = next(iter(colonnes.values())) if len(colonnes) == 1 else None
        for nom, v in list(colonnes.items()) + ([('Production', production)] if production else []):
            if len(v) != len(y):
                raise EnergyProductionLineError(
                    "« %s » : %d valeurs pour %d consommations (décimales : point, pas virgule)"
                    % (nom, len(v), len(y)))
        if production and (min(production) < 0 or sum(production) <= 0):
            if self.production is not None:
                raise EnergyProductionLineError('Production : valeur négative, ou série entièrement nulle')
            production = None                       # variable signée (écart de température…) : pas de ratio
        n = len(y) if self.baseline_count is None else self.baseline_count
        if isinstance(n, bool) or int(n) != n or not 0 < n <= len(y):
            raise EnergyProductionLineError(
                'périodes de référence : entier de 1 à %d attendu, %r reçu' % (len(y), n))
        n, coefficients = int(n), len(colonnes) + (self.imposed_intercept is None)
        if n <= coefficients:
            raise EnergyProductionLineError('%d périodes de référence pour %d coefficients : aucun degré de liberté'
                                            % (n, coefficients))
        if self.imposed_intercept is not None and not math.isfinite(float(self.imposed_intercept)):
            raise EnergyProductionLineError('constante imposée non finie')
        if not 0 < self.confidence < 1:
            raise EnergyProductionLineError('niveau de confiance : fraction entre 0 et 1 attendue (0,8 pour 80 %)')
        return y, colonnes, n, production

    @vider_si_refus
    def calculate(self):
        from ThermodynamicCycles.results_frame import clear_results
        clear_results(self)
        self.slopes = self.t_by_variable = self.series = None
        y, colonnes, n, production = self._donnees()

        import numpy as np
        import pandas as pd
        from IPMVP.IPMVP import cusum, regression_model

        noms = list(colonnes)
        X = pd.DataFrame({'x%d' % i: colonnes[k] for i, k in enumerate(noms, 1)})
        X_ref, y_ref = X.iloc[:n], pd.DataFrame({'y': y[:n]})
        if y_ref['y'].sum() <= 0:
            raise EnergyProductionLineError('consommation nulle sur toute la période de référence')
        A = X_ref.to_numpy()
        for nom, colonne in zip(noms, A.T):
            if np.ptp(colonne) == 0:
                raise EnergyProductionLineError('variable « %s » constante sur la période de référence' % nom)
        reduites = A / np.abs(A).max(axis=0)
        if self.imposed_intercept is None:
            reduites = np.column_stack([np.ones(n), reduites])
        if np.linalg.matrix_rank(reduites) < reduites.shape[1]:
            raise EnergyProductionLineError('variables colinéaires : leurs pentes ne sont pas séparables')

        modele, _, stats, conformite, _ = regression_model(
            X_ref, y_ref, 'reference', imposed_intercept=self.imposed_intercept, niveau_confiance=self.confidence,
            conformite_sur_valeurs_arrondies=False)
        brut = stats.attrs['valeurs_brutes']
        self.R2, self.RMSE, self.CV_RMSE = brut['r2'], brut['rmse'], brut['cv_rmse']
        self.slopes = dict(zip(noms, (float(a) for a in modele.coef_[0])))
        self.slope, self.intercept = self.slopes[noms[0]], float(modele.intercept_[0])
        self.t_by_variable = {k: brut['stat_t']['stat_t_x%d' % i] for i, k in enumerate(noms, 1)}
        t_const = brut['stat_t'].get('stat_t_const')
        self.t_values = ' ; '.join('%s %s' % (k, _fr(v, 3)) for k, v in [
            *self.t_by_variable.items(), *([('constante', t_const)] if t_const is not None else [])])
        self.equation = 'E%s = %s%s' % (' (%s)' % self.energy_unit if self.energy_unit else '', _fr(self.intercept), ''.join(
            ' %s %s × %s' % ('−' if a < 0 else '+', _fr(abs(a)), k) for k, a in self.slopes.items()))
        ecarts = self._ecarts(conformite, brut, noms, t_const)
        conforme = not ecarts
        self.verdict = 'conforme' if conforme else 'NON CONFORME : ' + ' ; '.join(ecarts)

        self.series = cusum(y, modele.predict(X)[:, 0])
        self.series.index = range(1, len(y) + 1)
        for k, v in colonnes.items():
            self.series[k] = v
        if production:
            self.specific_consumption = sum(y) / sum(production)
            self.series['conso_specifique'] = [e / p if p else None for e, p in zip(y, production)]
        final = float(self.series['cusum'].iloc[-1])
        # sans suivi, les résidus d'une droite à constante estimée ont une somme nulle : pas de bruit d'arrondi affiché
        self.cusum_final = 0.0 if abs(final) < 1e-9 * sum(y) else final
        self.cusum_max = float(self.series['cusum'].max())
        self.cusum_max_period = int(self.series['cusum'].idxmax())
        messages = self._talon(conforme) + self._economie(conforme, X, y, n, brut)
        self.message = ' '.join(messages)
        self.df = build_df(self, {r['l']: getattr(self, r['k']) for r in self.INTERFACE['resultats']})
        return self.df

    @staticmethod
    def _ecarts(conformite, brut, noms, t_const):
        """Critères non tenus, d'après la table de conformité de la librairie."""
        from IPMVP.IPMVP import SEUIL_CV_RMSE, SEUIL_R2
        seuil_t = _fr(brut['stat_t_normale95'], 3)
        textes = {'r2': 'R² %s < %s' % (_fr(brut['r2'], 3), _fr(SEUIL_R2)),
                  'cv_remse': 'CV(RMSE) %s > %s' % (_fr(brut['cv_rmse'], 3), _fr(SEUIL_CV_RMSE))}
        textes.update({'stat_t_x%d' % i: '|t| de « %s » %s < %s' % (
            k, _fr(abs(brut['stat_t']['stat_t_x%d' % i]), 3), seuil_t) for i, k in enumerate(noms, 1)})
        if t_const is not None:
            textes['stat_t_const'] = '|t| de la constante %s < %s' % (_fr(abs(t_const), 3), seuil_t)
        return [textes[k] for k, tenu in conformite['conformité IPMVP'].items() if not tenu]

    def _talon(self, conforme):
        raisons = []
        if not conforme:
            raisons.append('le modèle est non conforme')
        if self.intercept <= 0:
            raisons.append("la constante est négative ou nulle, ce qui n'a pas de sens physique pour un talon")
        if self.imposed_intercept is not None:
            raisons.append('la constante est imposée, pas mesurée')
        if raisons:
            return ['Pas de talon annoncé : %s.' % ' ; '.join(raisons)]
        self.base_load = self.intercept
        return ['Talon %s par période.' % ' '.join([_fr(self.base_load), str(self.energy_unit or '')]).strip()]

    def _economie(self, conforme, X, y, n, brut):
        """Économie de la période de suivi et sa précision, seulement si le modèle est conforme."""
        m = len(y) - n
        if not m:
            return []
        if not conforme:
            return ["Pas d'économie annoncée : un modèle non conforme ne prouve rien."]
        from IPMVP.IPMVP import incertitude_savings
        reference, suivi = X.iloc[:n], X.iloc[n:]
        moyenne = sum(y[:n]) / n
        economie = -float(self.series['ecart'].iloc[n:].sum())
        ligne = incertitude_savings(
            brut['rmse'], brut['ddof'], moyenne, economie / (m * moyenne), m, m, niveau_confiance=self.confidence,
            erreur_coefficients=True, X_reference=reference.to_numpy(), X_contrat=suivi.to_numpy(),
            X_reporting=suivi.to_numpy(), constante_estimee=self.imposed_intercept is None)['reporting']
        self.savings, self.savings_uncertainty = economie, ligne['precision_absolue_kwh']
        messages = []
        if abs(economie) <= self.savings_uncertainty:
            messages.append("Économie du suivi inférieure à sa précision : non démontrée.")
        elif economie < 0:
            messages.append('Le suivi consomme plus que la référence.')
        hors = ((suivi < reference.min()) | (suivi > reference.max())).any(axis=1)
        if hors.any():
            messages.append('%d période(s) de suivi hors de la plage de la référence : modèle extrapolé.' % hors.sum())
        return messages
