"""Bus de SIGNAUX inter-composants (donnees / consignes hors flux) -- GENERIQUE.

Un composant peut EMETTRE n'importe quelle grandeur de son modele et un autre la
RECEVOIR dans n'importe quel attribut de son modele, independamment des ports de
FLUX. C'est l'UTILISATEUR qui choisit, a la connexion, quoi transporter et dans
quel sens ; le noeud recepteur RECALCULE apres injection d'une consigne.

Fondation PUREMENT logique (testable, sans IHM) : par INTROSPECTION, on expose
TOUS les attributs scalaires du modele (parametres ET resultats) comme signaux
selectionnables. Aucun catalogue a maintenir : ca marche pour tout modele.

  - list_model_signals(model) : {nom_attribut: valeur_ou_None} scalaires selectionnables,
    plus les series horaires ANNUELLES (8 760 ou 8 784 nombres, cf. is_annual_series).
  - read_signal(model, attr) / apply_signal(model, attr, value) : lecture / injection.
  - SignalLink(source, src_attr, target, tgt_attr).propagate() : recopie la valeur.
"""

# attributs a NE PAS proposer comme signaux (ports, meta, structures)
_EXCLUDED = {'df', 'Timestamp', 'Inlet', 'Outlet', 'fluid', 'callback'}


def _is_scalar_signal(value):
    """Vrai si la valeur est un scalaire numerique (ou None = resultat non calcule)."""
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    return isinstance(value, (int, float))


#: Longueurs d'une ANNEE HORAIRE (annee normale, bissextile) : seules ces
#: series sont transportees par le bus, en plus des scalaires (2026-11-29).
LONGUEURS_SERIE_ANNUELLE = (8760, 8784)


def is_annual_series(value):
    """Vrai si la valeur est une serie horaire annuelle de nombres.

    Une liste, un tuple ou un tableau numpy de 8 760 (ou 8 784) nombres : la
    temperature exterieure d'une annee, par exemple. Les autres sequences
    (historiques, avertissements...) restent hors du bus.
    """
    if isinstance(value, (str, bytes, dict)) or not hasattr(value, '__len__'):
        return False
    try:
        if len(value) not in LONGUEURS_SERIE_ANNUELLE:
            return False
        premier = value[0]
    except Exception:
        return False
    return isinstance(premier, (int, float)) and not isinstance(premier, bool)         or type(premier).__module__ == 'numpy'


def list_model_signals(model):
    """Tous les attributs scalaires du modele (parametres + resultats),
    selectionnables comme signal EMIS ou RECU. {nom: valeur_ou_None}."""
    out = {}
    for name in sorted(vars(model)) if hasattr(model, '__dict__') else []:
        if name.startswith('_') or name in _EXCLUDED:
            continue
        try:
            value = getattr(model, name)
        except Exception:
            continue
        # ne pas proposer les ports/objets/chaines/listes, sauf une serie
        # horaire annuelle (8 760 valeurs)
        if _is_scalar_signal(value) or is_annual_series(value):
            out[name] = value
    return out


def read_signal(model, attr):
    """Lit la valeur de l'attribut `attr` du modele (grandeur emise)."""
    if not hasattr(model, attr):
        raise KeyError(f"{type(model).__module__.split('.')[-1]} n'a pas d'attribut '{attr}'")
    return getattr(model, attr)


def apply_signal(model, attr, value):
    """Injecte `value` dans l'attribut `attr` du modele (consigne recue).
    Le noeud recepteur doit ensuite RECALCULER pour en tenir compte."""
    setattr(model, attr, value)


class SignalLink:
    """Liaison de signal choisie par l'utilisateur : source.<src_attr> -> target.<tgt_attr>.

    La source doit avoir ete calculee avant propagate() ; la cible doit ensuite etre
    recalculee (elle 'fait son calcul' avec le parametre recu en entree)."""

    def __init__(self, source, src_attr, target, tgt_attr):
        self.source, self.src_attr = source, src_attr
        self.target, self.tgt_attr = target, tgt_attr

    def propagate(self, recompute=False):
        """Recopie la valeur emise dans la consigne du recepteur. Si recompute=True
        et que la cible expose calculate(), la relance."""
        value = read_signal(self.source, self.src_attr)
        apply_signal(self.target, self.tgt_attr, value)
        if recompute and hasattr(self.target, 'calculate'):
            self.target.calculate()
        return value
