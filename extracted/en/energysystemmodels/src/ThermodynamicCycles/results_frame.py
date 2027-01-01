"""Convention commune des resultats de modele : ``model.df`` et ``model.Timestamp``.

Regle du depot (boucle hydraulique/aeraulique, 2026-09-14) :

* chaque modele expose ses resultats dans un ``pandas.DataFrame`` nomme ``df`` ;
* le ``DataFrame`` a UNE colonne, nommee comme le module du modele
  (``CurvedBend``, ``TA_Valve``, ``StraightPipe``...) ;
* la premiere ligne est ``Timestamp`` ; elle porte la date du calcul
  (``datetime.now()`` au premier ``calculate()`` si l'appelant n'a rien impose,
  comme dans ``Aeraulic/StraightPipe`` et ``Aeraulic/_singular_base``) ;
* les grandeurs necessaires a l'exploitation (perte de charge, pressions
  d'entree et de sortie, debit, coefficient de perte) y figurent.

Ce module est headless (pas de Qt, pas de matplotlib).
"""

from datetime import datetime
from functools import wraps

import pandas as pd


# --------------------------------------------------------------------------- #
# Tableaux differes (25/12/2026). Un point fixe qui rejoue un modele des
# dizaines de fois ne lit que ses grandeurs scalaires : construire a chaque
# tour le ``df`` (un ``pandas.DataFrame`` par composant, 1 a 3 ms piece) coutait
# la moitie du temps de calcul d'un groupe froid raccorde. Dans le bloc
# ``with sans_tableaux():`` les modeles qui interrogent ``tableaux_demandes()``
# ne construisent pas leur ``df`` (il reste ce qu'il etait : ``[]`` sur un
# objet neuf). AUCUNE grandeur calculee ne change : seuls les tableaux
# manquent. Reserve aux objets intermediaires que l'appelant jette ; le
# calcul final se fait hors du bloc, ``df`` complet.
# --------------------------------------------------------------------------- #
import contextlib
import threading

_DIFFERE = threading.local()


def tableaux_demandes():
    """Faux dans un bloc ``sans_tableaux()`` (par thread), vrai partout ailleurs."""
    return not getattr(_DIFFERE, 'niveau', 0)


@contextlib.contextmanager
def sans_tableaux():
    """Bloc ou les modeles ne construisent pas leur ``df`` (blocs imbricables)."""
    _DIFFERE.niveau = getattr(_DIFFERE, 'niveau', 0) + 1
    try:
        yield
    finally:
        _DIFFERE.niveau -= 1


def stamp(model):
    """Horodate ``model`` si l'appelant n'a pas impose ``Timestamp``.

    Retourne l'horodatage retenu. Idempotent : un second ``calculate()`` garde
    le premier horodatage, sauf si l'appelant remet ``Timestamp`` a ``None``.
    """
    if getattr(model, 'Timestamp', None) is None:
        model.Timestamp = datetime.now()
    return model.Timestamp


def model_name(model):
    """Nom de colonne du ``df`` : le module du modele (``Object`` ne dit rien)."""
    return type(model).__module__.rsplit('.', 1)[-1]


def build_df(model, rows, name=None):
    """Construit le ``df`` a une colonne : ``Timestamp`` puis ``rows`` (ordonne).

    ``rows`` est un dictionnaire ``libelle -> valeur`` ; l'ordre est conserve.
    """
    stamp(model)
    index = ['Timestamp'] + list(rows.keys())
    values = [model.Timestamp] + list(rows.values())
    return pd.DataFrame({name or model_name(model): values}, index=index)


def completer_df(model, rows):
    """Ajoute ``rows`` (libelle -> valeur) A LA FIN du ``df`` deja construit.

    Les lignes existantes gardent leur libelle, leur ordre et leur valeur : un
    script qui les lit n'est pas touche. Un libelle deja present est refuse.
    Une valeur ``None`` reste ``None`` : grandeur sans objet pour ce calcul.
    """
    df = model.df
    doublons = [k for k in rows if k in df.index]
    if doublons:
        raise ValueError("lignes deja presentes dans le df : %s" % ', '.join(doublons))
    colonne = df.columns[0]
    valeurs = pd.Series(list(df[colonne]) + list(rows.values()), dtype=object)
    model.df = pd.DataFrame({colonne: valeurs.values},
                            index=list(df.index) + list(rows.keys()))
    return model.df


def etat_port(port):
    """``(T en degC, titre)`` d'un port a partir de (P, h).

    Titre ``None`` hors du domaine diphasique ; ``None`` aussi pour une grandeur
    que le fluide ne sait pas fournir (melange, incompressible).
    """
    from ThermodynamicCycles.FluidPort.FluidPort import ThermoPropsSI

    def lire(cle):
        try:
            return ThermoPropsSI(cle, 'P', port.P, 'H', port.h, port.fluid)
        except (ValueError, KeyError, NotImplementedError):
            return None

    T, x = lire('T'), lire('Q')
    return (None if T is None else T - 273.15,
            x if x is not None and 0.0 <= x <= 1.0 else None)


def with_timestamp(model, name=None):
    """Garantit la ligne ``Timestamp``, EN TETE du ``df`` deja construit.

    Pour les modeles qui batissent leur ``DataFrame`` a la main et n'ont jamais
    publie d'horodatage. Trois effets, dans cet ordre :

    1. ``stamp(model)`` -- horodate si l'appelant n'a rien impose. C'est le
       contrat du ``Timestamp`` : **l'appelant impose, le modele respecte**.
       Un enchainement quasi dynamique autour d'un modele a stockage pose la
       meme date sur tous les modeles statiques de l'iteration ; un modele qui
       ne porte pas la ligne casse cette horloge ;
    2. la ligne ``Timestamp`` est inseree EN TETE si elle manque ;
    3. si elle existe deja, sa valeur est reharmonisee avec ``model.Timestamp``
       sans changer sa position.

    Sans effet si ``model.df`` n'est pas un ``DataFrame`` (modele non calcule).
    Retourne ``model.df``.
    """
    stamp(model)
    df = getattr(model, 'df', None)
    if not isinstance(df, pd.DataFrame) or df.shape[1] < 1:
        return df
    colonne = name or df.columns[0]
    if 'Timestamp' in [str(i) for i in df.index]:
        df.loc['Timestamp', colonne] = model.Timestamp
        model.df = df
        return df
    entete = pd.DataFrame({colonne: [model.Timestamp]}, index=['Timestamp'])
    model.df = pd.concat([entete, df])
    return model.df


def _port_pressure(port):
    if port is None:
        return None
    p = getattr(port, '_P', None)
    if p is None:
        p = getattr(port, 'P', None)
    return p


def finalize_df(model):
    """Complete ``model.df`` avec les lignes communes a tout modele de reseau.

    Ajoute, si elles manquent, la pression de chaque port (``P_in_Pa`` /
    ``P_out_Pa`` pour un deux-ports ; ``<port>.P_Pa`` pour un multi-ports)
    et le debit masse ``F_kgs``. Ne touche pas aux lignes deja presentes
    (un modele qui publie ``Outlet.P(Pa)`` ou ``P_out_Pa`` garde son libelle).
    Retourne ``model.df``.
    """
    df = getattr(model, 'df', None)
    if not isinstance(df, pd.DataFrame):
        return df
    labels = [str(i) for i in df.index]
    joined = '|'.join(labels)
    inlets = sorted(a for a in vars(model) if a.startswith('Inlet'))
    outlets = sorted(a for a in vars(model) if a.startswith('Outlet'))
    two_port = inlets == ['Inlet'] and outlets == ['Outlet']
    extra = []  # (libelle, valeur), dans l'ordre d'ajout
    if two_port:
        if not any(k in joined for k in ('P_in', 'Inlet.P')):
            extra.append(('P_in_Pa', _port_pressure(model.Inlet)))
        if not any(k in joined for k in ('P_out', 'Outlet.P')):
            extra.append(('P_out_Pa', _port_pressure(model.Outlet)))
        if not any(k in joined for k in ('F_kgs', 'Inlet.F', 'Qv (m3/s)')):
            extra.append(('F_kgs', getattr(model.Inlet, 'F', None)))
    else:
        for name in inlets + outlets:
            lab = f'{name}.P_Pa'
            if lab not in labels and name + '.P' not in joined:
                extra.append((lab, _port_pressure(getattr(model, name))))
    if not extra:
        model.df = df
        return df
    if df.shape[1] == 1 and df.dtypes.iloc[0] == object:
        # Chemin rapide (16/11/2026) : UNE construction au lieu d'un
        # agrandissement ``df.loc[lab] = v`` par ligne, qui recopie le tableau a
        # chaque fois (2,5 ms par appel, repete a chaque iteration du solveur
        # nodal : 7,4 s sur 14,9 a l'ouverture d'une scene de 168 noeuds).
        # Colonne unique de type objet : memes libelles, meme ordre, memes
        # valeurs stockees telles quelles, type objet conserve -- resultat
        # identique a l'agrandissement (verifie par test).
        # ``None`` -> NaN : l'agrandissement par ``df.loc`` faisait cette
        # conversion ; elle est reproduite pour un tableau identique.
        col = df.columns[0]
        valeurs = [float('nan') if v is None else v for _, v in extra]
        ajout = pd.DataFrame({col: pd.Series(valeurs, index=[k for k, _ in extra], dtype=object)})
        df = pd.concat([df, ajout])
    else:
        for lab, val in extra:
            df.loc[lab] = val
    model.df = df
    return df


def clear_results(model, interface=None):
    """Vide les résultats déclarés dans l'INTERFACE (sauf un champ qui est aussi une entrée) et le ``df``."""
    interface = interface or model.INTERFACE
    entrees = {c['k'] for g in ('parametres', 'choix') for c in interface.get(g, [])}
    for r in interface['resultats']:
        if r['k'] not in entrees:
            setattr(model, r['k'], None)
    if getattr(model, 'df', ()) is not None:   # attribut absent : cree ; None : convention propre a la classe
        model.df = []


def _vider_apres_refus(model):
    """`clear_results`, plus l'état des ports de SORTIE déclarés : l'aval ne doit pas lire le calcul précédent.

    Le port reste le même objet (liaisons et rappels conservés) ; les attributs privés évitent de propager.
    """
    clear_results(model)
    for nom in model.INTERFACE.get('sorties', []):
        port = getattr(model, nom, None)
        for k in ('F', 'P', 'h', 'T', 'S', 'w', 'RH', 'F_dry', 'rho', 'cp'):
            if port is None:
                break
            prive = '_' + k
            if prive in vars(port):
                setattr(port, prive, None)
            elif k in vars(port):
                setattr(port, k, None)


def vider_si_refus(calculate):
    """Décorateur de ``calculate`` : un calcul refusé ne laisse pas les résultats du calcul précédent.

    Un champ vide (None) qui fait échouer une opération devient un ``ValueError`` nommant les champs vides ;
    l'erreur d'origine reste chaînée.
    """
    @wraps(calculate)
    def protege(self, *args, **kwargs):
        try:
            return calculate(self, *args, **kwargs)
        except (TypeError, AttributeError) as e:
            _vider_apres_refus(self)
            vides = [c['k'] for c in self.INTERFACE['parametres'] if getattr(self, c['k'], None) is None]
            if not vides:
                raise
            # un champ vidé alors qu'il a un défaut est le premier suspect
            defauts = {c['k']: c.get('defaut') for c in self.INTERFACE['parametres']}
            suspects = [k for k in vides if defauts[k] is not None] or vides
            raise ValueError("donnée manquante, champ(s) vide(s) : %s" % ', '.join(suspects)) from e
        except (ZeroDivisionError, OverflowError) as e:
            _vider_apres_refus(self)
            raise ValueError("calcul impossible avec ces valeurs (%s) : vérifier leurs ordres de grandeur et leurs "
                             "unités" % type(e).__name__) from e
        except Exception as e:
            _vider_apres_refus(self)
            if type(e).__module__.startswith('fluids'):      # solveur délégué : pas de solution avec ces données
                raise ValueError("calcul impossible avec ces valeurs (%s de fluids : %s) : vérifier leurs ordres de "
                                 "grandeur et leurs unités" % (type(e).__name__, e)) from e
            raise
    return protege
