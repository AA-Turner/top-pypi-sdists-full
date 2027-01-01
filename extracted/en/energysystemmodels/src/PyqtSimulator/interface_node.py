# -*- coding: utf-8 -*-
"""Nœud construit depuis l'``INTERFACE`` d'une classe de calcul (VB117).

Champs, choix et résultats viennent de ``Classe.INTERFACE`` (voir
``energysystemmodels.interface``) : un paramètre ajouté au modèle apparaît dans son
nœud sans rien recopier. Une sous-classe donne ``MODELE`` (la classe de calcul) et
``EXEMPLE`` (le cas publié pré-rempli), et déclare ses prises ``INPUTS`` / ``OUTPUTS``
dans l'ordre de ``entrees`` / ``sorties``.

* champ vide = valeur par défaut du MODÈLE (souvent « non renseigné »), jamais celle de
  l'exemple ; un texte illisible est refusé en nommant le champ ;
* listes et dictionnaires (compositions, parois) : littéral Python ;
* le refus du modèle devient l'infobulle du nœud, qui est marqué invalide.
"""
import ast

from NodeEditor.nodeeditor.utils import dumpException
from PyqtSimulator.calc_node_base import SaisieIllisible, UpstreamUnavailable, lire_nombre
from PyqtSimulator.nodes.esm_node_helpers import (
    CalcNode, air_out, fluid_out, fmt, make_air_port, make_fluid_port)


def _libelle(p):
    return "%s (%s)" % (p['l'], p['u']) if p.get('u') not in (None, '', '-') else p['l']


def _texte(v):
    return "" if v is None else v if isinstance(v, (int, float)) and not isinstance(v, bool) else str(v)


class InterfaceNode(CalcNode):
    #: classe de calcul portant ``INTERFACE`` ; sans elle la sous-classe est abstraite
    MODELE = None
    #: {attribut: valeur} du cas publié pré-rempli
    EXEMPLE = {}
    #: ports d'entrée qui peuvent rester non reliés ; une sortie que le modèle n'alimente alors pas vaut ``None``
    ENTREES_FACULTATIVES = ()
    SIGNAL_SOCKET_POS = ("center", 50, 0, 0)

    def __init_subclass__(cls, **kw):
        super().__init_subclass__(**kw)
        if cls.MODELE is None:
            return
        itf = cls.MODELE.INTERFACE
        cles = {p['k'] for p in itf.get('parametres', []) + itf.get('choix', [])}
        inconnus = set(cls.EXEMPLE) - cles
        if inconnus:
            raise TypeError("%s : EXEMPLE hors INTERFACE : %s" % (cls.__name__, sorted(inconnus)))
        for prises, ports in (('INPUTS', 'entrees'), ('OUTPUTS', 'sorties')):
            if len(cls.__dict__.get(prises, ())) != len(itf.get(ports, [])):
                raise TypeError("%s : %s doit avoir %d prise(s)" % (cls.__name__, prises, len(itf.get(ports, []))))
        cls.FIELDS = [(p['k'], _libelle(p), _texte(cls.EXEMPLE.get(p['k'], p.get('defaut'))))
                      for p in itf.get('parametres', [])]
        cls.CHOICES = [(c['k'], c['l'], [str(o) for o in c['options']],
                        str(cls.EXEMPLE.get(c['k'], c.get('defaut')))) for c in itf.get('choix', [])]
        cls.RESULTS = [(r['k'], _libelle(r)) for r in itf.get('resultats', [])]
        cls.SIGNAL_LABELS = {r['k']: _libelle(r) for r in itf.get('resultats', [])}
        cls.OPTIONAL_INPUT_INDICES = tuple(i for i, n in enumerate(itf.get('entrees', []))
                                           if n in cls.ENTREES_FACULTATIVES)
        # sans sortie (compteur, dimensionnement), rien en aval ne tirerait le calcul
        cls.TERMINAL_EVAL = bool(cls.__dict__['INPUTS']) and not cls.__dict__['OUTPUTS']
        cls.HEIGHT = 140 + 24 * (len(cls.FIELDS) + len(cls.CHOICES) + len(cls.RESULTS))
        cls.WIDTH = 320

    # ------------------------------------------------------------ saisie
    def _valeur(self, p):
        """Valeur du champ pour le modèle ; vide = défaut du modèle."""
        k, defaut = p['k'], p.get('defaut')
        texte = str(self.get_param_text(k, "")).strip()
        if not texte:
            return defaut
        if isinstance(defaut, str):
            return texte                             # champ texte : nom de fluide, par exemple
        if isinstance(defaut, (list, dict)) or texte[0] in "[{(":
            try:
                return ast.literal_eval(texte)
            except (ValueError, SyntaxError):
                raise SaisieIllisible("%s : liste ou dictionnaire illisible (« %s »)" % (p['l'], texte))
        v = lire_nombre(texte, None, p['l'])
        return int(v) if isinstance(defaut, int) and not isinstance(defaut, bool) and v == int(v) else v

    def _configured_model(self):
        """Modèle neuf, réglé avec tous les paramètres et choix de son INTERFACE."""
        from PyqtSimulator.nodes.signal_bus import inject_incoming
        m, itf = self.MODELE(), self.MODELE.INTERFACE
        for p in itf.get('parametres', []):
            self.num_brut(p['k'])
            setattr(m, p['k'], self._valeur(p))
        for c in itf.get('choix', []):
            options = {str(o): o for o in c['options']}
            lu = self.choice(c['k'], str(c.get('defaut')))
            if lu not in options:
                raise ValueError("%s : « %s » inconnu (%s)" % (c['l'], lu, ', '.join(options)))
            setattr(m, c['k'], options[lu])
        inject_incoming(self, m)
        return m

    def num_brut(self, key):
        """Recopie dans l'état du nœud le texte du champ affiché, s'il existe."""
        if hasattr(self, "content") and key in self.content.edits:
            self._params[key] = self.content.edits[key].text()

    # ------------------------------------------------------------ calcul
    def _charger_entrees(self, m):
        from AHU.Connect import Air_connect
        from ThermodynamicCycles.Connect import Fluid_connect
        for i, nom in enumerate(m.INTERFACE.get('entrees', [])):
            amont, sortie = self.getInputWithSocketIndex(i)
            if amont is None:
                if nom in self.ENTREES_FACULTATIVES:
                    continue
                raise UpstreamUnavailable("Entrée %d (%s) non reliée" % (i + 1, nom))
            flux, port = amont.eval(sortie), getattr(m, nom)
            if type(port).__name__ == 'AirPort':
                Air_connect(port, make_air_port(flux))
            else:
                Fluid_connect(port, make_fluid_port(flux))

    def _publier(self, m):
        for k, _ in self.RESULTS:
            v = getattr(m, k, None)
            nombre = isinstance(v, (int, float)) and not isinstance(v, bool)
            self.show_result(k, "-" if v is None else fmt(v, "%.5g") if nombre else str(v))

    def _entrees_lues(self, m):
        """Courants d'entrée dans l'ordre des prises, tirés comme `_charger_entrees` (sans rien relier)."""
        flux = []
        for i, nom in enumerate(m.INTERFACE.get('entrees', [])):
            amont, sortie = self.getInputWithSocketIndex(i)
            if amont is None:
                if nom in self.ENTREES_FACULTATIVES:
                    flux.append((i, None, False))
                    continue
                raise UpstreamUnavailable("Entrée %d (%s) non reliée" % (i + 1, nom))
            flux.append((i, amont.eval(sortie), True))
        return flux

    def _relier_entrees(self, m, flux):
        from AHU.Connect import Air_connect
        from ThermodynamicCycles.Connect import Fluid_connect
        noms = m.INTERFACE.get('entrees', [])
        for i, courant, relie in flux:
            if not relie:
                continue
            port = getattr(m, noms[i])
            if type(port).__name__ == 'AirPort':
                Air_connect(port, make_air_port(courant))
            else:
                Fluid_connect(port, make_fluid_port(courant))

    def _eval_memorise(self):
        """Classes à `MEMO_EVAL` : même déroulement que `evalImplementation` (réglage du modèle et
        signaux d'abord, courants amont ensuite), le calcul étant épargné à lectures identiques.
        Rend ``(vrai, valeur)`` si le calcul a été épargné, sinon ``(faux, clé, modèle, courants)``."""
        memo = self.__dict__.get('_memo_eval')
        # mémoire valable seulement si le nœud est resté dans l'état du calcul mémorisé
        precedent = self._memo_eval_lue(memo[0]) if memo else None
        self._model, self.value = None, None
        m = self._configured_model()
        cle = self._memo_eval_cle(())                # champs et signaux, lus AVANT de tirer l'amont
        flux = self._entrees_lues(m)
        if cle is not None:
            cle = cle + (repr(flux),)
        if precedent is not None and cle is not None and precedent[0] == cle:
            import copy
            self._model, self.df = precedent[1], getattr(precedent[1], 'df', None)
            self.value = copy.deepcopy(precedent[3])
            return True, cle, m, flux
        self._memo_eval = None
        return False, cle, m, flux

    def evalImplementation(self):
        if self._memo_eval_active():
            return self._evalImplementationMemo()
        self._model, self.value = None, None
        try:
            m = self._configured_model()
            self._charger_entrees(m)
            m.calculate()
            self._publier(m)
            sorties = [getattr(m, n) for n in m.INTERFACE.get('sorties', [])]
            flux = [None if self.ENTREES_FACULTATIVES and p.F is None
                    else air_out(p) if type(p).__name__ == 'AirPort' else fluid_out(p) for p in sorties]
        except UpstreamUnavailable:
            raise                                    # message en infobulle, sans trace (CalcNode.eval)
        except Exception as e:
            for k, _ in self.RESULTS:
                self.show_result(k, "-")             # aucun résultat périmé à côté d'un refus
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            self.markDescendantsDirty()
            if not isinstance(e, ValueError):
                dumpException(e)
            return None
        self._model, self.df = m, getattr(m, 'df', None)
        self.value = flux[0] if len(flux) == 1 else flux if any(f is not None for f in flux) or not flux else None
        self.markDirty(False)
        self.markInvalid(False)
        self.grNode.setToolTip("")
        self.markDescendantsDirty()
        self.evalChildren()
        return self.value

    def _evalImplementationMemo(self):
        """`evalImplementation` des classes à `MEMO_EVAL` : mêmes étapes, dans le même ordre ; seul
        `calculate()` (et la publication de résultats inchangés) est épargné à lectures identiques."""
        cle = None
        try:
            epargne, cle, m, courants = self._eval_memorise()
            if not epargne:
                self._relier_entrees(m, courants)
                m.calculate()
                self._publier(m)
                sorties = [getattr(m, n) for n in m.INTERFACE.get('sorties', [])]
                flux = [None if self.ENTREES_FACULTATIVES and p.F is None
                        else air_out(p) if type(p).__name__ == 'AirPort' else fluid_out(p) for p in sorties]
        except UpstreamUnavailable:
            self._memo_eval = None
            raise                                    # message en infobulle, sans trace (CalcNode.eval)
        except Exception as e:
            self._memo_eval = None
            for k, _ in self.RESULTS:
                self.show_result(k, "-")             # aucun résultat périmé à côté d'un refus
            self.markInvalid()
            self.grNode.setToolTip(str(e))
            self.markDescendantsDirty()
            if not isinstance(e, ValueError):
                dumpException(e)
            return None
        if not epargne:
            self._model, self.df = m, getattr(m, 'df', None)
            self.value = flux[0] if len(flux) == 1 else flux if any(f is not None for f in flux) or not flux else None
        self.markDirty(False)
        self.markInvalid(False)
        if not epargne:
            self._memo_eval_ecrite(cle, self.value)  # le calcul a réussi : aucun refus n'arrive ici
        self.grNode.setToolTip("")
        self.markDescendantsDirty()
        self.evalChildren()
        return self.value
