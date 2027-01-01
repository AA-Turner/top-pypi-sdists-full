import pandas as pd

from .apply_heat_exchange_above import apply_heat_exchange_above
from .apply_heat_exchange_below import apply_heat_exchange_below
from .check_additional_heat_exchanges import check_additional_heat_exchanges
from .draw_hen_from_df import draw_hen_from_df
from .stream_splitting import rules_fail, split_design
debug_iteration = 1  # Itération pour laquelle le debug est activé

###############################"GHE########################################"""""
def graphical_hen_design(self, plot=False, U=None, split_streams=True):
    """Conception gloutonne du réseau, au-dessus puis en dessous du pincement.

    Elle respecte le bilan d'énergie de chaque flux et ne dépasse jamais la
    récupération MER. Sans division de flux, elle ne garantit pas les utilités
    minimales (mesuré le 13/12/2026 : Yang 2025 Ex2, Qh 7 158 kW pour 4 935 au MER ;
    9SP, 25 256 pour 13 600 ; Souza 2016, 253 pour 120 ; cas à 7 courants de Zoheir,
    1 618 kW pour 326 à ΔTmin 5 K).

    ``split_streams`` (booléen) — division de flux (Linnhoff & Hindmarsh 1983) :

    * ``True`` (défaut) : de chaque côté du pincement, la division n'est faite QUE si
      une règle échoue : règle du nombre (au-dessus N_chaud > N_froid, en dessous
      N_froid > N_chaud) ou règle des CP (aucun appariement admis : au-dessus
      CP_chaud ≤ CP_froid, en dessous CP_chaud ≥ CP_froid). Si les deux règles sont
      tenues, le côté est conçu par l'heuristique d'origine, inchangée ;
    * ``False`` : heuristique d'origine des deux côtés, telle qu'elle était codée avant
      la division (résultats identiques, vérifié sur 15 cas).

    Un côté divisé est conçu par la méthode du pincement (Linnhoff & Hindmarsh 1983 ;
    Kemp 2007, ch. 4) : division à un niveau au pincement quand elle est faisable
    (`stream_splitting.single_split_design`), sinon appariements en série en partant
    du pincement, chaque appariement cochant un flux, sous contrôle de l'analyse du
    problème restant (`stream_splitting.series_design`). ΔT ≥ ΔTmin dans chaque
    échangeur ; les colonnes ``HS_branch_mCp``, ``CS_branch_mCp`` et ``split``
    décrivent les branches. ``self.split_sides`` liste les côtés divisés.

    Choix (``True``) : l'heuristique d'origine est gardée telle quelle si elle atteint
    la cible MER. Sinon, la division ci-dessus (si une règle échoue), puis les
    appariements AU PINCEMENT avec la règle des CP (boucle C4 : `series_design` avec
    ``pinch_matches``, utile quand aucune règle n'échoue mais que l'origine manque la
    cible, Yang 2025 Ex2) ; une construction n'est retenue que si elle récupère
    STRICTEMENT plus que la précédente. ``self.graphical_construction`` dit laquelle
    (« origine », « division », « pincement ») ; ``self.split_rejected`` liste les côtés
    d'une division écartée. Vérifié par
    test/PinchAnalysis/test_graphical_hen_division.py (golden avant division, cible
    MER, bilans) et test_graphical_hen_bilan_energie.py.
    """
    if not isinstance(split_streams, bool):
        raise TypeError(f"split_streams : booléen True/False attendu (reçu {split_streams!r})")
    if not split_streams:
        self.split_rejected = []
        self.graphical_construction = "origine"
        return _graphical_hen_design(self, plot=plot, U=U, split_streams="never")
    def recovered(df) -> float:
        return float(df["HeatExchanged"].sum()) if not df.empty else 0.0

    # trois constructions de la méthode du pincement, la plus ancienne d'abord ; la
    # suivante n'est retenue que si elle récupère STRICTEMENT plus (un cas déjà au MER
    # avec l'heuristique d'origine reste identique au bit près)
    ref = _graphical_hen_design(self, plot=False, U=U, split_streams="never")
    best, best_rec = "never", recovered(ref)
    mer = float(self.heat_recovery)
    self.split_rejected = []
    if best_rec < mer - 1e-6:
        res = _graphical_hen_design(self, plot=False, U=U, split_streams="auto")
        sides = list(self.split_sides)
        if sides and recovered(res) > best_rec + 1e-6:
            best, best_rec = "auto", recovered(res)
        elif sides:
            self.split_rejected = sides
        if best_rec < mer - 1e-6:
            res = _graphical_hen_design(self, plot=False, U=U, split_streams="pinch")
            if recovered(res) > best_rec + 1e-6:
                best, best_rec = "pinch", recovered(res)
    rejected = self.split_rejected
    res = _graphical_hen_design(self, plot=False, U=U, split_streams=best)
    self.split_rejected = rejected
    self.graphical_construction = {"never": "origine", "auto": "division",
                                   "pinch": "pincement"}[best]
    if plot:
        draw_hen_from_df(self.df_exchangers)
    return res


def _graphical_hen_design(self, plot=False, U=None, split_streams="auto"):
    """Corps de `graphical_hen_design` : ``"auto"`` (division si une règle échoue),
    ``"never"`` (heuristique d'origine), ``"always"`` (interne, tests) ou ``"pinch"``
    (les deux côtés par la méthode du pincement avec appariements au pincement)."""
    if split_streams not in ("auto", "never", "always", "pinch"):
        raise ValueError(f"split_streams : 'auto', 'never', 'always' ou 'pinch' (reçu {split_streams!r})")
    # Initialiser une liste pour les échangeurs installés
    self.heat_exchangers = []
    self.remaining_recoverable_heat = self.heat_recovery  # Track remaining recoverable heat
    self.used_streams = set()  # Track streams that have already been used

    if U is not None:
        self.U = float(U)
    elif not hasattr(self, 'U'):
        self.U = 1000.0

    # Initialize remaining stream lists
    self.remain_stream_list_above = self.stream_list_above.copy()
    self.remain_stream_list_below = self.stream_list_below.copy()



    split_sides = []
    for side, df, comb in (("above", self.stream_list_above, self.combinations_above),
                           ("below", self.stream_list_below, self.combinations_below)):
        if split_streams in ("always", "pinch") or (split_streams == "auto" and rules_fail(df, comb, side)):
            split_sides.append(side)
    self.split_sides = split_sides
    split_hex = {}
    for side in split_sides:
        df = self.stream_list_above if side == "above" else self.stream_list_below
        split_hex[side], rest = split_design(df, float(self.Pinch_Temperature), side,
                                             pinch_matches=split_streams == "pinch")
        if side == "above":
            self.remain_stream_list_above = rest
        else:
            self.remain_stream_list_below = rest

    # === Échanges au-dessus du pinch ===
    if "above" in split_sides:
        self.heat_exchangers.extend(split_hex["above"])
    elif not self.combinations_above.empty:
        for i in range(len(self.combinations_above)):
            comb = self.combinations_above.iloc[i]
            one_HS_df = self.remain_stream_list_above[self.remain_stream_list_above['id'] == comb['HS_id']]
            one_CS_df = self.remain_stream_list_above[self.remain_stream_list_above['id'] == comb['CS_id']]

            # Debug: Print the combination being tested

            # print(f"\nEvaluating combination above the pinch: HS_id={comb['HS_id']}, CS_id={comb['CS_id']}")

            if not one_HS_df.empty and not one_CS_df.empty:
                one_HS_df, one_CS_df,self.remain_stream_list_above = apply_heat_exchange_above(one_HS_df, one_CS_df,self.remain_stream_list_above,self.remaining_recoverable_heat,self.used_streams,self.heat_exchangers)

    # === Échanges en-dessous du pinch ===
    if "below" in split_sides:
        self.heat_exchangers.extend(split_hex["below"])
    elif not self.combinations_below.empty:
        for i in range(len(self.combinations_below)):
            comb = self.combinations_below.iloc[i]
            one_HS_df = self.remain_stream_list_below[self.remain_stream_list_below['id'] == comb['HS_id']]
            one_CS_df = self.remain_stream_list_below[self.remain_stream_list_below['id'] == comb['CS_id']]

            # Debug: Print the combination being tested

            # print(f"\nEvaluating combination below the pinch: HS_id={comb['HS_id']}, CS_id={comb['CS_id']}")

            if not one_HS_df.empty and not one_CS_df.empty:
                one_HS_df, one_CS_df,self.remain_stream_list_below = apply_heat_exchange_below(one_HS_df, one_CS_df,self.remain_stream_list_below,self.remaining_recoverable_heat,self.used_streams,self.heat_exchangers)


    # === Vérifier et ajouter les échanges supplémentaires en boucle ===
  

    additional_heat_exchanges_above,self.remain_stream_list_above = check_additional_heat_exchanges(self.remain_stream_list_above)
    # print(additional_heat_exchanges_above)
    additional_heat_exchanges_below,self.remain_stream_list_below = check_additional_heat_exchanges(self.remain_stream_list_below)
    # print(additional_heat_exchanges_below)

    # Ajouter les échanges supplémentaires à la liste des échangeurs
    self.heat_exchangers.extend(additional_heat_exchanges_above)
    self.heat_exchangers.extend(additional_heat_exchanges_below)

    # === Construction finale du DF des échangeurs ===
    self.df_exchangers = pd.DataFrame(self.heat_exchangers)

    if not self.df_exchangers.empty:
        self.df_exchangers = self.df_exchangers[self.df_exchangers['HeatExchanged'] > 0.5]
        self.df_exchangers = self.df_exchangers.sort_values(by="HeatExchanged", ascending=False).reset_index(drop=True)

        if 'UA' in self.df_exchangers.columns:
            # UA est en kW/K (car HeatExchanged est en kW), donc conversion de U vers kW/m2K.
            u_w_m2k = float(self.U)
            u_kw_m2k = u_w_m2k / 1000.0
            self.df_exchangers['U'] = u_w_m2k
            self.df_exchangers['U_kW_m2K'] = u_kw_m2k
            self.df_exchangers['ExchangeArea'] = self.df_exchangers['UA'] / u_kw_m2k

        # chaleur totale récupérée
        self.total_heat_recovered = self.df_exchangers['HeatExchanged'].sum()
        self.percent_recovered = 100 * self.total_heat_recovered / self.heat_recovery
    else:
        # Aucun échange trouvé
        self.total_heat_recovered = 0.0
        self.percent_recovered = 0.0
    if plot:
        draw_hen_from_df(self.df_exchangers)
    return self.df_exchangers