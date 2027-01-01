"""Courbe composite grande (GCC), duties et detection du pincement.

Methode du pincement classique -- I. C. Kemp, *Pinch Analysis and Process
Integration*, 2e ed., Butterworth-Heinemann / IChemE User Guide, 2007.

DETECTION DU PINCEMENT (story 80-19)
------------------------------------
Le pincement est la (ou les) temperature(s) ou la GCC touche zero. Trois cas
existent, et un seul etait traite :

  'unique'   un seul point a zero -- le cas nominal, INCHANGE ;
  'seuil'    aucun pincement interne (*threshold problem*) : la GCC ne touche
             zero qu'a une EXTREMITE. Il n'y a pas de pincement, seulement une
             utilite unique. Les duties restent justes ;
  'multiple' la GCC touche zero a plusieurs temperatures -- cas classique et
             documente, dont un seul point etait rendu, en silence.

`has_pinch`, `pinch_case` et `Pinch_Temperatures` (liste complete) portent
desormais cette information.

⚠️ `Pinch_Temperature` (singulier) est CONSERVEE meme dans le cas 'seuil',
pour ne pas casser `calculation_below_above_stream`, qui la compare a des
temperatures et leverait un TypeError sur None. La carte de la story
recommandait `None` + `has_pinch` : ce serait plus net, mais cela exige de
neutraliser `below_above_stream` DANS LA MEME PASSE. C'est un arbitrage
humain, pas une decision de ce module. `has_pinch` suffit a ne plus prendre
une extremite de courbe pour un pincement.

TOLERANCE DE COMPARAISON A ZERO
-------------------------------
`cumulative_delta_H == 0` est une egalite FLOTTANTE sur une somme cumulee :
elle n'a aucune raison d'etre satisfaite aux arrondis pres. Si aucun point
n'y tombe, `.values[0]` levait un `IndexError` nu ; si un point y tombait par
accident numerique, il creait un faux pincement.

La tolerance est RELATIVE a l'echelle du probleme -- une tolerance absolue en
kW n'aurait pas le meme sens sur un reseau de 10 kW et sur un reseau de
10 MW. Elle vaut `PINCH_REL_TOL` fois l'amplitude de la GCC, avec un plancher
absolu pour les reseaux quasi nuls.
"""

import pandas as pd


PINCH_REL_TOL = 1e-9
"""Tolerance RELATIVE a l'amplitude de la GCC pour la detection du zero."""

PINCH_ABS_FLOOR = 1e-12
"""Plancher absolu, pour un reseau d'amplitude nulle ou quasi nulle."""


class NoPinchFoundError(ValueError):
    """La GCC ne touche zero nulle part, meme a la tolerance declaree.

    Sous-classe de ValueError pour rester rattrapable, mais nomme la cause :
    l'ancien code levait un `IndexError` nu depuis `.values[0]`, qui ne disait
    rien du probleme thermique.
    """


def _pinch_temperatures(gcc, tol):
    """Toutes les temperatures ou la GCC touche zero, a `tol` pres."""
    proches = gcc[gcc['cumulative_delta_H'].abs() <= tol]
    return list(gcc.loc[proches.index, 'T_shifted'].values)


def surplus_deficit(self):
    #print("self.df_intervals:::::!!!!!",self.df_intervals)
    # Group by 'IntervalName' and aggregate the values
    self.df_surplus_deficit = self.df_intervals.groupby('IntervalName').agg({
        'Tsup': 'first',  # Keep the first value
        'Tinf': 'first',  # Keep the first value
        'StreamName':  lambda x: list(x),  # Keep the first value
        'mCp': 'sum',  # Sum the 'mCp' values
        'StreamType': lambda x: list(x),  # Keep the first value
        'delta_T': 'first',  # Sum the 'delta_T' values
        'delta_H': 'sum'  # Sum the 'delta_H' values
    }).reset_index()

    # Sort by 'Tsup' in descending order
    #print("self.df_surplus_deficit==0===:::::",self.df_surplus_deficit)
    self.df_surplus_deficit = self.df_surplus_deficit.sort_values(by='Tsup', ascending=False)
    #print("self.df_surplus_deficit==1===:::::",self.df_surplus_deficit)
    self.df_surplus_deficit['cumulative_delta_H'] =self.df_surplus_deficit['delta_H'].cumsum()
    
    #print("self.df_surplus_deficit['cumulative_delta_H']=======::::::::",self.df_surplus_deficit['cumulative_delta_H'] )

    self.Heating_duty=pd.to_numeric(self.df_surplus_deficit['cumulative_delta_H'], errors='coerce').min()
    if self.Heating_duty>= 0:
        self.Heating_duty = 0
    else:
        self.Heating_duty = abs(self.Heating_duty)



    # Créer une ligne avec la valeur 0 pour 'cumulative_delta_H'
    self.cumulative_delta_H = pd.concat([pd.Series([0], name='cumulative_delta_H'), self.df_surplus_deficit['cumulative_delta_H']], ignore_index=True)

    # Ajouter la nouvelle ligne à self.Heating_duty
    self.cumulative_delta_H = pd.DataFrame(self.Heating_duty + self.cumulative_delta_H)

    # Concaténer les deux colonnes dans un nouveau DataFrame
    self.GCC = pd.concat([self.df_T_shifted, self.cumulative_delta_H], axis=1)

    # Récupérer la valeur de cumulative_delta_H correspondante
    self.Cooling_duty = self.GCC.loc[self.GCC['T_shifted'].idxmin(), 'cumulative_delta_H']

    # --- Detection du pincement (story 80-19) ---------------------------
    # Tolerance RELATIVE a l'echelle du probleme : voir la docstring du
    # module. Une egalite flottante sur une somme cumulee n'a aucune raison
    # d'etre satisfaite aux arrondis pres.
    amplitude = float(pd.to_numeric(
        self.GCC['cumulative_delta_H'], errors='coerce').abs().max())
    tol = max(PINCH_REL_TOL * amplitude, PINCH_ABS_FLOOR)

    self.Pinch_Temperatures = _pinch_temperatures(self.GCC, tol)
    if not self.Pinch_Temperatures:
        raise NoPinchFoundError(
            "la courbe composite grande ne touche zero nulle part a la "
            "tolerance de %r (amplitude %r) : ni pincement, ni probleme a "
            "seuil exploitable. Verifier les flux et le delta_T minimal."
            % (tol, amplitude))

    # Cas a SEUIL (threshold problem) : une seule utilite est requise, et la
    # GCC ne touche zero qu'a une EXTREMITE de la plage de temperatures. Il
    # n'y a alors PAS de pincement -- l'ancien code rendait cette extremite
    # comme si c'en etait un.
    self.has_pinch = not (self.Heating_duty == 0 or self.Cooling_duty == 0)
    if not self.has_pinch:
        self.pinch_case = 'seuil'
    elif len(self.Pinch_Temperatures) > 1:
        self.pinch_case = 'multiple'
    else:
        self.pinch_case = 'unique'

    # Conservee pour l'aval (calculation_below_above_stream la compare a des
    # temperatures) : la premiere valeur, comme auparavant. Le cas nominal
    # est donc INCHANGE (AC1). `has_pinch` dit si elle a le sens d'un
    # pincement ; `Pinch_Temperatures` les porte toutes.
    self.Pinch_Temperature = self.Pinch_Temperatures[0]
    

