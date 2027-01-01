"""Stockage par batterie et autoconsommation d'une production photovoltaïque.

MODÈLE
------
Bilan d'énergie pas à pas (réservoir d'énergie, pas de modèle
électrochimique) :

- la production sert d'abord la consommation du même pas (autoconsommation
  directe) ;
- le surplus charge la batterie, dans la limite de la puissance de charge et
  de la place disponible sous `soc_max` ; le reste est injecté au réseau ;
- le déficit est couvert par la décharge, dans la limite de la puissance de
  décharge et de l'énergie disponible au-dessus de `soc_min` ; le reste est
  soutiré au réseau.

Énergie stockée E (kWh) : E += P_charge · η_c · Δt − P_décharge / η_d · Δt −
autodécharge. Le rendement aller-retour η = η_c · η_d est réparti également
(η_c = η_d = √η) s'il n'est pas donné séparément.

CE QUE LE MODÈLE NE FAIT PAS — écrit plutôt que masqué
-------------------------------------------------------
Pas de vieillissement ni de perte de capacité, pas de variation du rendement
avec la puissance ou l'état de charge, pas de limite de courant ni de
tension, pas de pilotage tarifaire (heures creuses) : la stratégie est
l'autoconsommation maximale, gloutonne, sans prévision. Aucune valeur
« typique » n'est fournie par défaut : capacité, puissances et rendement
sont des données constructeur à saisir (invariant n°1 du dépôt).

VALIDATION
----------
Kalogirou, *Solar Energy Engineering* 2e éd. (2014), Example 9.9 p. 522,
éq. 9.45 (``kalogirou_2014``, relu) : charge de nuit DC 375 Wh, rendements
batterie 75 % et distribution 95 % : EA = 375/(0,75 × 0,95) = 526,3 Wh.
Rejoué sur ``Batterie`` (rendement aller-retour 0,75) et
``simuler_autoconsommation`` en deux pas d'une heure : 526,3 Wh chargés le
jour couvrent exactement les 394,7 Wh (= 375/0,95) demandés la nuit, stock
revenu à zéro, pertes 131,6 Wh ; écart 1e-12 relatif (arrondi de l'ouvrage
au dixième de Wh exclu). Test : test/PV/test_batterie_kalogirou_9_9.py.
"""

import math

import numpy as np
import pandas as pd


class Batterie:
    """Batterie stationnaire vue comme un réservoir d'énergie.

    Parameters
    ----------
    capacite_kwh : float
        Capacité nominale (kWh), > 0.
    puissance_charge_kw, puissance_decharge_kw : float
        Puissances maximales côté courant alternatif (kW), > 0. Si
        `puissance_decharge_kw` est omise, elle vaut la puissance de charge.
    rendement_aller_retour : float
        Rendement d'un cycle complet charge + décharge, dans ]0 ; 1].
        Ignoré si `rendement_charge` et `rendement_decharge` sont donnés.
    soc_min, soc_max : float
        Bornes de l'état de charge (fraction de la capacité) ; la profondeur
        de décharge utile vaut soc_max − soc_min. Défaut 0 et 1 (toute la
        capacité nominale est utilisable : à restreindre selon la fiche
        constructeur).
    soc_initial : float or None
        État de charge au premier pas ; défaut soc_min (batterie vide).
    autodecharge_par_jour : float
        Fraction de l'énergie stockée perdue par jour ; défaut 0 (négligée).
    """

    def __init__(self, capacite_kwh, puissance_charge_kw,
                 rendement_aller_retour=None, puissance_decharge_kw=None,
                 rendement_charge=None, rendement_decharge=None,
                 soc_min=0.0, soc_max=1.0, soc_initial=None,
                 autodecharge_par_jour=0.0):
        self.capacite_kwh = _positif(capacite_kwh, 'capacite_kwh')
        self.puissance_charge_kw = _positif(puissance_charge_kw,
                                            'puissance_charge_kw')
        self.puissance_decharge_kw = _positif(
            puissance_charge_kw if puissance_decharge_kw is None
            else puissance_decharge_kw, 'puissance_decharge_kw')
        if rendement_charge is not None and rendement_decharge is not None:
            self.rendement_charge = _fraction(rendement_charge,
                                              'rendement_charge')
            self.rendement_decharge = _fraction(rendement_decharge,
                                                'rendement_decharge')
        elif rendement_aller_retour is not None:
            eta = _fraction(rendement_aller_retour, 'rendement_aller_retour')
            self.rendement_charge = self.rendement_decharge = math.sqrt(eta)
        else:
            raise ValueError(
                "Batterie : rendement_aller_retour (ou rendement_charge et "
                "rendement_decharge) requis — donnée constructeur, pas de "
                "valeur par défaut.")
        if not 0 <= soc_min < soc_max <= 1:
            raise ValueError("Batterie : 0 <= soc_min < soc_max <= 1 requis "
                             "(soc_min=%r, soc_max=%r)." % (soc_min, soc_max))
        self.soc_min, self.soc_max = float(soc_min), float(soc_max)
        soc_initial = self.soc_min if soc_initial is None else soc_initial
        if not self.soc_min <= soc_initial <= self.soc_max:
            raise ValueError("Batterie : soc_initial=%r hors de [soc_min ; "
                             "soc_max]." % (soc_initial,))
        self.soc_initial = float(soc_initial)
        if not 0 <= autodecharge_par_jour < 1:
            raise ValueError("Batterie : autodecharge_par_jour dans [0 ; 1[.")
        self.autodecharge_par_jour = float(autodecharge_par_jour)

    @property
    def rendement_aller_retour(self):
        return self.rendement_charge * self.rendement_decharge

    @property
    def energie_utile_kwh(self):
        return (self.soc_max - self.soc_min) * self.capacite_kwh


def _positif(x, nom):
    x = float(x)
    if not x > 0:
        raise ValueError("Batterie : %s = %r doit être > 0." % (nom, x))
    return x


def _fraction(x, nom):
    x = float(x)
    if not 0 < x <= 1:
        raise ValueError("Batterie : %s = %r hors de ]0 ; 1]." % (nom, x))
    return x


def _pas_heures(index, pas_h):
    if pas_h is not None:
        return float(pas_h)
    if isinstance(index, pd.DatetimeIndex) and len(index) > 1:
        # en secondes, quelle que soit l'unité interne de l'index (ns, us...)
        ecarts = index.to_series().diff().dt.total_seconds().to_numpy()[1:] / 3600
        if not np.allclose(ecarts, ecarts[0]):
            raise ValueError("simuler_autoconsommation : pas de temps "
                             "irrégulier ; fournir des séries régulières.")
        return float(ecarts[0])
    raise ValueError("simuler_autoconsommation : pas_h requis (index non "
                     "horodaté).")


def simuler_autoconsommation(production_kw, consommation_kw, batterie=None,
                             pas_h=None):
    """Autoconsommation d'une production, avec ou sans batterie.

    Parameters
    ----------
    production_kw, consommation_kw : pandas.Series
        Puissances moyennes sur chaque pas (kW), même index. Une production
        négative (consommation de veille de l'onduleur la nuit) est comptée
        comme une consommation.
    batterie : Batterie or None
    pas_h : float or None
        Durée du pas (h) ; déduite d'un index horodaté régulier si omise.

    Returns
    -------
    serie : pandas.DataFrame
        Par pas, en kW : production, consommation, autoconso_directe,
        charge, decharge, injection, soutirage ; soc (fraction) et
        energie_stockee_kwh en fin de pas.
    bilan : dict
        Énergies annuelles (kWh), taux d'autoconsommation (part de la
        production consommée sur place), taux d'autoproduction (part de la
        consommation couverte), pertes, cycles équivalents.
    """
    prod = pd.Series(production_kw, dtype=float)
    conso = pd.Series(consommation_kw, dtype=float)
    if len(prod) != len(conso) or not prod.index.equals(conso.index):
        raise ValueError("simuler_autoconsommation : production et "
                         "consommation doivent avoir le même index.")
    if (conso < 0).any():
        raise ValueError("simuler_autoconsommation : consommation négative.")
    dt = _pas_heures(prod.index, pas_h)

    p = prod.to_numpy()
    c = conso.to_numpy() + np.clip(-p, 0, None)   # veille onduleur
    p = np.clip(p, 0, None)
    n = len(p)
    directe = np.minimum(p, c)
    surplus, deficit = p - directe, c - directe
    charge, decharge = np.zeros(n), np.zeros(n)
    soc, stock = np.zeros(n), np.zeros(n)

    b = batterie
    if b is not None:
        e = b.soc_initial * b.capacite_kwh
        e_min, e_max = b.soc_min * b.capacite_kwh, b.soc_max * b.capacite_kwh
        garde = (1 - b.autodecharge_par_jour) ** (dt / 24)
        for i in range(n):
            if surplus[i] > 0:
                charge[i] = min(surplus[i], b.puissance_charge_kw,
                                max(e_max - e, 0) / (b.rendement_charge * dt))
                e += charge[i] * b.rendement_charge * dt
            elif deficit[i] > 0:
                decharge[i] = min(deficit[i], b.puissance_decharge_kw,
                                  max(e - e_min, 0) * b.rendement_decharge / dt)
                e -= decharge[i] / b.rendement_decharge * dt
            e *= garde                     # autodécharge sur tout le stock
            stock[i], soc[i] = e, e / b.capacite_kwh

    injection = surplus - charge
    soutirage = deficit - decharge
    serie = pd.DataFrame({
        'production': prod.to_numpy(), 'consommation': conso.to_numpy(),
        'autoconso_directe': directe, 'charge': charge, 'decharge': decharge,
        'injection': injection, 'soutirage': soutirage,
        'soc': soc, 'energie_stockee_kwh': stock}, index=prod.index)

    e_prod, e_conso = p.sum() * dt, c.sum() * dt
    e_charge, e_decharge = charge.sum() * dt, decharge.sum() * dt
    autoconso = (directe.sum() + charge.sum()) * dt
    bilan = {
        'production_kwh': e_prod,
        'consommation_kwh': e_conso,
        'autoconsommation_directe_kwh': directe.sum() * dt,
        'charge_kwh': e_charge,
        'decharge_kwh': e_decharge,
        'injection_kwh': injection.sum() * dt,
        'soutirage_kwh': soutirage.sum() * dt,
        'taux_autoconsommation': autoconso / e_prod if e_prod > 0 else float('nan'),
        'taux_autoproduction': ((directe.sum() + decharge.sum()) * dt / e_conso
                                if e_conso > 0 else float('nan')),
    }
    if b is not None:
        e0 = b.soc_initial * b.capacite_kwh
        bilan.update({
            'variation_stock_kwh': stock[-1] - e0 if n else 0.0,
            'pertes_kwh': e_charge - e_decharge - ((stock[-1] - e0) if n else 0.0),
            'cycles_equivalents': (e_decharge / b.energie_utile_kwh
                                   if b.energie_utile_kwh > 0 else 0.0),
        })
    return serie, bilan


# ----------------------------------------------------------------------
# Étude de capacité et figure
# ----------------------------------------------------------------------

def etude_capacites(production_kw, consommation_kw, capacites,
                    puissance_kw_par_kwh, rendement_aller_retour,
                    soc_min=0.0, soc_max=1.0, autodecharge_par_jour=0.0,
                    pas_h=None):
    """Compare plusieurs capacités de batterie sur le même site.

    Chaque batterie a une puissance proportionnelle à sa capacité
    (`puissance_kw_par_kwh` x capacité, en charge comme en décharge) et les
    mêmes rendement et bornes d'état de charge. Capacité 0 : sans batterie.

    Returns
    -------
    pandas.DataFrame
        Index `capacite_kwh` ; colonnes taux_autoconsommation,
        taux_autoproduction, injection_kwh, soutirage_kwh, pertes_kwh,
        cycles_equivalents. Les séries pas à pas de chaque capacité sont dans
        `etude.attrs["series"][capacite]`.
    """
    lignes, series = [], {}
    for cap in capacites:
        cap = float(cap)
        if cap < 0:
            raise ValueError("etude_capacites : capacité %r < 0." % (cap,))
        cle = int(cap) if cap == int(cap) else cap
        b = None if cap == 0 else Batterie(
            cap, puissance_kw_par_kwh * cap,
            rendement_aller_retour=rendement_aller_retour, soc_min=soc_min,
            soc_max=soc_max, autodecharge_par_jour=autodecharge_par_jour)
        serie, bilan = simuler_autoconsommation(production_kw, consommation_kw,
                                                batterie=b, pas_h=pas_h)
        series[cle] = serie
        lignes.append({
            'capacite_kwh': cle,
            'taux_autoconsommation': bilan['taux_autoconsommation'],
            'taux_autoproduction': bilan['taux_autoproduction'],
            'injection_kwh': bilan['injection_kwh'],
            'soutirage_kwh': bilan['soutirage_kwh'],
            'pertes_kwh': bilan.get('pertes_kwh', 0.0),
            'cycles_equivalents': bilan.get('cycles_equivalents', 0.0),
        })
    etude = pd.DataFrame(lignes).set_index('capacite_kwh')
    etude.attrs['series'] = series
    return etude


def _semaines_types(index):
    """Lundi suivant le 1er juillet et le 8 janvier de l'année des données."""
    annee = index[len(index) // 2].year
    choix = []
    for mois, jour, nom in ((7, 1, "Semaine d'été"), (1, 8, "Semaine d'hiver")):
        t = pd.Timestamp(year=annee, month=mois, day=jour, tz=index.tz)
        t += pd.Timedelta(days=(7 - t.dayofweek) % 7)
        choix.append((t, nom))
    return choix


def tracer_autoconsommation(serie, semaines=None, etude=None, titre=None,
                            figsize=None):
    """Figure : production, consommation et état de charge sur des semaines
    types et, si `etude` est fournie, autoconsommation et autoproduction
    selon la capacité de la batterie.

    Parameters
    ----------
    serie : DataFrame rendu par simuler_autoconsommation (index horodaté).
    semaines : liste de (début, titre) ; début = date (texte ou Timestamp).
        Défaut : semaine d'été (lundi après le 1er juillet) et d'hiver (lundi
        après le 8 janvier) de l'année des données.
    etude : DataFrame rendu par etude_capacites, ou None.
    titre : complément du titre des semaines (ex. "batterie de 20 kWh").

    Returns
    -------
    matplotlib.figure.Figure
    """
    import matplotlib.pyplot as plt          # pas au niveau module (invariant n°5)
    if not isinstance(serie.index, pd.DatetimeIndex):
        raise ValueError("tracer_autoconsommation : la série doit être "
                         "horodatée.")
    if semaines is None:
        semaines = _semaines_types(serie.index)
    n = len(semaines) + (1 if etude is not None else 0)
    fig, axes = plt.subplots(1, n, figsize=figsize or (5 * n, 4), squeeze=False)
    axes = axes[0]
    for ax, (debut, nom) in zip(axes, semaines):
        t0 = pd.Timestamp(debut)
        if serie.index.tz is not None and t0.tz is None:
            t0 = t0.tz_localize(serie.index.tz)
        s = serie.loc[t0:t0 + pd.Timedelta(days=7)]
        if s.empty:
            raise ValueError("tracer_autoconsommation : aucune donnée pour la "
                             "semaine du %s." % (t0,))
        ax.plot(s.index, s['production'], color='orange', lw=1,
                label='production (kW)')
        ax.plot(s.index, s['consommation'], color='grey', lw=1,
                label='consommation (kW)')
        if s['energie_stockee_kwh'].any():
            ax2 = ax.twinx()
            ax2.fill_between(s.index, 100 * s['soc'], color='tab:green',
                             alpha=0.3, label='état de charge (%)')
            ax2.set_ylim(0, 100)
            ax2.set_ylabel('état de charge (%)')
        ax.set_title(nom + (' — ' + titre if titre else ''))
        ax.set_ylabel('kW')
        ax.tick_params(axis='x', labelrotation=45)
        ax.legend(loc='upper left', fontsize=8)
    if etude is not None:
        ax = axes[-1]
        ax.plot(etude.index, 100 * etude['taux_autoconsommation'], marker='o',
                label='autoconsommation')
        ax.plot(etude.index, 100 * etude['taux_autoproduction'], marker='s',
                label='autoproduction')
        ax.set_xlabel('capacité de la batterie (kWh)')
        ax.set_ylabel('%')
        ax.set_title('Selon la capacité de la batterie')
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    fig.tight_layout()
    return fig
