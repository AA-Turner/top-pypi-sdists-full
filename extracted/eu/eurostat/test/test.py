# -*- coding: utf-8 -*-
"""
@author: Noemi E. Cazzaniga - 2024
@email: noemi.cazzaniga@polimi.it
"""


## Examples in README.md


import eurostat

toc = eurostat.get_toc()
print('get_toc =')
print(toc[0])
print(toc[340:343])

toc_df = eurostat.get_toc_df()
print('get_toc_df =')
print(toc_df)

df = eurostat.subset_toc_df(toc_df, 'fleet')
print('subset_toc_df =')
print(df)

pars = eurostat.get_pars('DEMO_POPMDCTZ')
print('pars =')
print(pars)

par_values = eurostat.get_par_values('DEMO_POPMDCTZ', 'sex')
print('par_values =')
print(par_values)

dic = eurostat.get_dic('DEMO_POPMDCTZ')
print('dic =')
print(dic)

dic = eurostat.get_dic('DEMO_POPMDCTZ', 'sex', full=False, frmt='df')
print('dic =')
print(dic)

data = eurostat.get_data('DEMO_POPMDCTZ')
print('data[0] =')
print(data[0])
print('data[90:95] =')
print(data[90:95])

data = eurostat.get_data('DEMO_POPMDCTZ', True)
print('data[0] =')
print(data[0])
print('data[90:95] =')
print(data[90:95])

code = 'DEMO_POPMDCTZ'
pars = eurostat.get_pars(code)
print('pars =')
print(pars)
par_values = eurostat.get_par_values(code, 'geo')
print('par_values= ')
print(par_values)
my_filter_pars = {'startPeriod': 2023, 'geo': ['BE','BG']}
data = eurostat.get_data(code, filter_pars=my_filter_pars)
print('data[0] =')
print(data[0])
print('data[18:20] =')
print(data[18:20])

code = 'DEMO_POPMDCTZ'
pars = eurostat.get_pars(code)
print('pars =')
print(pars)
par_values = eurostat.get_par_values(code, 'geo')
print('par_values= ')
print(par_values)
my_filter_pars = {'startPeriod': 2023, 'geo': ['BE','BG']}
data = eurostat.get_data(code, True, filter_pars=my_filter_pars)
print('data[0] =')
print(data[0])
print('data[18:20] =')
print(data[18:20])

data = eurostat.get_data_df('DEMO_POPMDCTZ')
print('data =')
print(data)

data = eurostat.get_data_df('DEMO_POPMDCTZ', True)
print('data =')
print(data)

code = 'DEMO_POPMDCTZ'
pars = eurostat.get_pars(code)
print('pars =')
print(pars)
par_values = eurostat.get_par_values(code, 'geo')
print('par_values= ')
print(par_values)
my_filter_pars = {'startPeriod': 2023, 'geo': ['BE','BG']}
data = eurostat.get_data_df(code, filter_pars=my_filter_pars)
print('data =')
print(data)

code = 'DEMO_POPMDCTZ'
pars = eurostat.get_pars(code)
print('pars =')
print(pars)
par_values = eurostat.get_par_values(code, 'geo')
print('par_values= ')
print(par_values)
my_filter_pars = {'startPeriod': 2023, 'geo': ['BE','BG']}
data = eurostat.get_data_df(code, descr=True, filter_pars=my_filter_pars)
print('data =')
print(data)
