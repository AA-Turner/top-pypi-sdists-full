# -*- coding: utf-8 -*-
"""
@author: Noemi E. Cazzaniga - 2024
@email: noemi.cazzaniga@polimi.it
"""

from eurostat.eurostat import get_data, get_data_df,\
                              get_dic, get_pars, get_par_values,\
                              get_requests_args, get_toc, get_toc_df,\
                              set_requests_args, setproxy, subset_toc_df

__all__ = ['get_data', 'get_data_df', 'get_dic',\
           'get_pars', 'get_par_values', 'get_requests_args',\
           'get_toc', 'get_toc_df', 'set_requests_args',\
           'setproxy', 'subset_toc_df']
