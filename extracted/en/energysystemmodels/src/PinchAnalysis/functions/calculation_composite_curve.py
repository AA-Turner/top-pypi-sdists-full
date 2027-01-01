import pandas as pd

def _cumul_max(composite):
    """Enthalpie cumulee maximale d'une composite, 0 si elle est vide."""
    if composite.empty:
        return 0.0
    return float(composite['cumulative_delta_H'].max())


def composite_curve(self):
    # Définition des fonctions d'agrégation pour chaque colonne
    agg_functions = {'delta_H': 'sum', 'mCp': 'sum', 'Tsup': 'last', 'Tinf': 'last', 'StreamName': lambda x: list(x)}

    # Groupement par IntervalName et StreamType avec application des fonctions d'agrégation
    composite_curve = self.df_intervals.groupby(['IntervalName', 'StreamType']).agg(agg_functions).reset_index()
    composite_curve = composite_curve.sort_values(by=['StreamType', 'Tsup'], ascending=[True, True])

    # Créer des copies des DataFrames résultants
    self.cold_composite_curve = composite_curve[composite_curve['StreamType'] == 'CS'].copy()
    self.hot_composite_curve = composite_curve[composite_curve['StreamType'] == 'HS'].copy()

    # Calcul de la somme cumulée par StreamType
    self.cold_composite_curve['delta_H'] =-1*self.cold_composite_curve['delta_H']
    self.cold_composite_curve['mCp'] =-1*self.cold_composite_curve['mCp']
    self.cold_composite_curve['cumulative_delta_H'] = self.cold_composite_curve['delta_H'].cumsum()
    self.hot_composite_curve['cumulative_delta_H'] = self.hot_composite_curve['delta_H'].cumsum()

    # Une etude peut ne porter QUE des flux chauds (tout part en utilite froide)
    # ou que des flux froids : la composite manquante vaut alors 0 kW. `max()`
    # sur une serie vide levait `max() iterable argument is empty` -- un refus
    # de calculer la, alors que le cas est parfaitement legitime et que sa
    # reponse est connue. Boucle 2026-09-14, it. 17.
    self.cold_stream = _cumul_max(self.cold_composite_curve)
    self.hot_stream = _cumul_max(self.hot_composite_curve)

    self.heat_recovery=self.hot_stream-self.Cooling_duty
    #self.heat_recovery=self.cold_stream-self.Heating_duty


    # Afficher le résultat
    self.cold_composite_curve
    self.hot_composite_curve


    # Création du nouveau dataframe avec une ligne supplémentaire
    if self.hot_composite_curve.empty:
        hcc_data = {'T': [], 'Q': []}          # aucun flux chaud a tracer
    else:
        hcc_data = {'T': [self.hot_composite_curve['Tinf'].min()] + self.hot_composite_curve['Tsup'].tolist(),
                    'Q': [0] + self.hot_composite_curve['cumulative_delta_H'].tolist()}



    self.df_hcc = pd.DataFrame(hcc_data)
    self.df_hcc


    # Création du nouveau dataframe avec une ligne supplémentaire
    if self.cold_composite_curve.empty:
        ccc_data = {'T': [], 'Q': []}          # aucun flux froid a tracer
    else:
        ccc_data = {'T': [self.cold_composite_curve['Tinf'].min()] + self.cold_composite_curve['Tsup'].tolist(),
                    'Q': [0] + self.cold_composite_curve['cumulative_delta_H'].tolist()+self.Cooling_duty}

    self.df_ccc = pd.DataFrame(ccc_data)
    self.df_ccc
