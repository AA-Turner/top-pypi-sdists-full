import logging
from ThermodynamicCycles.FluidPort.FluidPort import FluidPort
from ThermodynamicCycles.Mixer.Mixer import mixing_enthalpy
import contextlib
import threading
import uuid

# --------------------------------------------------------------------------- #
# Registre des nœuds hydrauliques (loi des nœuds de Kirchhoff).
#
# Piège « État global » de CLAUDE.md : ce registre était UN dictionnaire de
# module partagé par tout le processus. Deux simulations menées dans deux
# threads se mêlaient, et un `reset_network()` de l'une effaçait le réseau de
# l'autre en cours de calcul.
#
# Désormais (09/11/2026) :
#   * le THREAD PRINCIPAL garde `_hydraulic_nodes`, le registre historique --
#     comportement inchangé pour l'IHM, les scripts et les tests ;
#   * tout AUTRE thread reçoit son propre registre, créé à la demande ;
#   * `hydraulic_network_scope()` isole un calcul dans un registre neuf, même
#     au sein d'un thread (une requête d'un serveur web réutilise son thread) ;
#   * chaque port retient le registre où il a été connecté : la loi des nœuds
#     le retrouve quel que soit le thread ou la portée qui la déclenche ;
#   * les modifications de structure (connexion, détachement, remise à zéro)
#     passent par un verrou.
# --------------------------------------------------------------------------- #

#: Registre du thread principal (nom historique, conservé).
_hydraulic_nodes = {}
_LOCAL = threading.local()
_LOCK = threading.RLock()
DEBUG_HYDRAULIC_CONNECT = False


def _thread_default_registry():
    if threading.current_thread() is threading.main_thread():
        return _hydraulic_nodes
    reg = getattr(_LOCAL, 'default', None)
    if reg is None:
        reg = _LOCAL.default = {}
    return reg


def current_registry():
    """Registre des nœuds hydrauliques en vigueur dans le thread courant."""
    pile = getattr(_LOCAL, 'scopes', None)
    return pile[-1] if pile else _thread_default_registry()


def _registry_of(port):
    """Registre où le port a été connecté ; sinon celui du thread courant."""
    reg = getattr(port, '_hydraulic_registry', None)
    return reg if reg is not None else current_registry()


@contextlib.contextmanager
def hydraulic_network_scope():
    """Isole les connexions faites dans le bloc dans un registre NEUF.

        with hydraulic_network_scope():
            Fluid_connect(b.Inlet, a.Outlet)
            ...

    Les ports connectés dans le bloc gardent ce registre après sa sortie (leur
    loi des nœuds continue de fonctionner) ; `reset_network()` dans le bloc ne
    vide que lui. Rend le registre (dictionnaire) pour inspection.
    """
    pile = getattr(_LOCAL, 'scopes', None)
    if pile is None:
        pile = _LOCAL.scopes = []
    reg = {}
    pile.append(reg)
    try:
        yield reg
    finally:
        pile.pop()

def Fluid_connect(inlet=FluidPort(), outlet=FluidPort()):
    """Relie une entree a une sortie.

    Relier une MEME entree a plusieurs sorties forme un noeud de melange : les
    debits s'y ajoutent (Kirchhoff). Pour REBRANCHER une entree, la detacher
    d'abord (``detach_port(inlet)``), sinon l'ancien debit reste compte (VB49).
    """
    # Ajouter cette connexion aux listes de connexions
    if inlet not in outlet.connected_inlets:
        outlet.connected_inlets.append(inlet)
    if outlet not in inlet.connected_outlets:
        inlet.connected_outlets.append(outlet)
    
    # Copier les propriétés du fluide (seulement si définies dans outlet)
    if outlet.fluid is not None:
        inlet.fluid = outlet.fluid
    if outlet.h is not None:
        inlet.h = outlet.h
    if outlet.F is not None:
        inlet.F = outlet.F
    if outlet.S is not None:
        inlet.S = outlet.S
    if outlet.T is not None:
        inlet.T = outlet.T

    # La COMPOSITION voyage avec le courant. Sans cela un melange traverse une
    # connexion et ressort en corps pur : le backend `mixture` n'irriguait aucun
    # composant, et aucun schema multi-constituants n'avait de sens (verrou de
    # l'axe procede, boucle 2026-09-14). La base (mole/masse) suit la
    # composition : la separer de sa base rendrait le melange ininterpretable.
    if getattr(outlet, 'composition', None):
        inlet.composition = dict(outlet.composition)
        inlet.composition_basis = getattr(outlet, 'composition_basis', None)
        backend = getattr(outlet, 'thermo_backend', None)
        if backend and backend != 'coolprop':
            inlet.thermo_backend = backend
        phase = getattr(outlet, '_mix_phase', None)
        if phase is not None:
            inlet._mix_phase = phase
        eos = getattr(outlet, '_mix_eos', None)
        if eos is not None:
            inlet._mix_eos = eos
    
    # Gérer les pressions avec propagation des callbacks
    if inlet.P is not None:
        outlet.P = inlet.P
    else:
        inlet.P = outlet.P
    
    # Créer ou mettre à jour le nœud hydraulique
    with _LOCK:
        node_id = _create_or_update_hydraulic_node(inlet, outlet)
    
    # Sauvegarder les callbacks originaux
    original_inlet_callback = getattr(inlet, 'callback', None)
    original_outlet_callback = getattr(outlet, 'callback', None)
    
    # Créer une référence croisée pour la synchronisation
    inlet._connected_port = outlet
    outlet._connected_port = inlet
    
    # Créer des callbacks qui appliquent la loi de Kirchhoff
    def inlet_kirchhoff_callback():
        if original_inlet_callback:
            original_inlet_callback()
        _apply_kirchhoff_law(inlet)
    
    def outlet_kirchhoff_callback():
        if original_outlet_callback:
            original_outlet_callback()
        _apply_kirchhoff_law(outlet)
    
    # Assigner les nouveaux callbacks
    inlet.callback = inlet_kirchhoff_callback
    outlet.callback = outlet_kirchhoff_callback
    
    # Calculer les propriétés
    inlet.calculate_properties()
    outlet.calculate_properties()
    
    return "connectés"

def _create_or_update_hydraulic_node(inlet, outlet):
    """Crée ou met à jour un nœud hydraulique pour gérer les connexions multiples."""
    
    # Chercher si l'un des ports appartient déjà à un nœud
    existing_node_id = None
    registry = current_registry()

    # L'outlet est potentiellement un point de jonction (plusieurs inlets connectés)
    if hasattr(outlet, 'node_id') and outlet.node_id and outlet.node_id in _registry_of(outlet):
        existing_node_id = outlet.node_id
        registry = _registry_of(outlet)
    # L'inlet est potentiellement un point de jonction (plusieurs outlets connectés)
    elif hasattr(inlet, 'node_id') and inlet.node_id and inlet.node_id in _registry_of(inlet):
        existing_node_id = inlet.node_id
        registry = _registry_of(inlet)
    inlet._hydraulic_registry = registry
    outlet._hydraulic_registry = registry

    # Si on trouve un nœud existant, y ajouter les ports
    if existing_node_id:
        node = registry[existing_node_id]

        # Ajouter l'inlet comme une nouvelle branche sortante du nœud
        if inlet not in node['branches_out']:
            node['branches_out'].append(inlet)
            inlet.node_id = existing_node_id

        # L'outlet reste le point central du nœud
        if outlet not in node['center_ports']:
            node['center_ports'].append(outlet)
            outlet.node_id = existing_node_id
            
        if DEBUG_HYDRAULIC_CONNECT:
            print(f"🔗 Nœud existant {existing_node_id[:8]}... étendu: centre={len(node['center_ports'])}, branches={len(node['branches_out'])}")
        return existing_node_id
    
    # Sinon, créer un nouveau nœud
    else:
        node_id = str(uuid.uuid4())
        registry[node_id] = {
            'center_ports': [outlet],  # Le port de sortie du composant amont (ex: PUMP.Outlet)
            'branches_out': [inlet],   # Les ports d'entrée des composants aval (ex: VALVE.Inlet)
            'pressure': outlet.P or inlet.P
        }
        inlet.node_id = node_id
        outlet.node_id = node_id
        if DEBUG_HYDRAULIC_CONNECT:
            print(f"🆕 Nouveau nœud {node_id[:8]}... créé: 1 centre, 1 branche")
        return node_id

def _apply_kirchhoff_law(port):
    """Applique la loi de Kirchhoff (conservation de débit et homogénéité de pression) au nœud."""
    nodes = _registry_of(port)
    if not port.node_id or port.node_id not in nodes:
        return

    node = nodes[port.node_id]

    # Éviter les boucles infinies
    if hasattr(port, '_applying_kirchhoff'):
        return
    
    try:
        port._applying_kirchhoff = True
        
        # 1. HOMOGÉNÉITÉ DES PRESSIONS : tous les ports du nœud ont la même pression
        # PRIORITÉ: Le port qui a déclenché le callback a la priorité
        # Cela permet à la pression imposée en aval (ex: SINK) de remonter correctement en amont
        target_pressure = port.P  # Le port qui vient de changer
        
        if target_pressure is not None:
            # Égaliser les pressions des ports centraux (ex: PUMP.Outlet ou VALVE.Outlet)
            for center_port in node['center_ports']:
                if center_port.P != target_pressure:
                    old_P_str = f"{center_port.P/100000:.3f}" if center_port.P is not None else "None"
                    if DEBUG_HYDRAULIC_CONNECT:
                        print(f"🔧 NŒUD KIRCHHOFF: Égalisation pression centre {old_P_str}→{target_pressure/100000:.3f} bar")
                    # Désactiver temporairement le callback pour éviter les boucles
                    original_callback = center_port.callback
                    center_port.callback = None
                    center_port.P = target_pressure
                    center_port.callback = original_callback
                    # Appeler manuellement le callback original APRÈS l'égalisation
                    if original_callback:
                        original_callback()
            
            # Égaliser les pressions des branches sortantes (ex: VALVE.Inlet ou SINK.Inlet)
            for branch_port in node['branches_out']:
                if branch_port.P != target_pressure:
                    old_P_str = f"{branch_port.P/100000:.3f}" if branch_port.P is not None else "None"
                    if DEBUG_HYDRAULIC_CONNECT:
                        print(f"🔧 NŒUD KIRCHHOFF: Égalisation pression branche {old_P_str}→{target_pressure/100000:.3f} bar")
                    # Désactiver temporairement le callback pour éviter les boucles
                    original_callback = branch_port.callback
                    branch_port.callback = None
                    branch_port.P = target_pressure
                    branch_port.callback = original_callback
                    # Appeler manuellement le callback original APRÈS l'égalisation
                    if original_callback:
                        original_callback()
            
            node['pressure'] = target_pressure

        # 1bis. CONSERVATION DU DÉBIT en SÉRIE (jonction 1->1) : le débit du port qui
        # vient de changer se propage à l'AUTRE port du nœud (Σ F = 0 à la jonction).
        # UNIQUEMENT sous ordonnanceur ACTIF (contexte d'équilibre réseau) : en usage
        # SYNCHRONE (montage Fluid_connect, mélange direct), l'égalisation prématurée
        # corromprait des débits non encore initialisés (régression node_mixing).
        try:
            from ThermodynamicCycles.FluidPort.propagation import get_active_scheduler
            _net_active = get_active_scheduler() is not None
        except Exception:
            _net_active = False
        if (_net_active and port.F is not None and port.F > 0
                and len(node['center_ports']) == 1 and len(node['branches_out']) == 1):
            if node['branches_out'][0] is port:
                other = node['center_ports'][0]
            elif node['center_ports'][0] is port:
                other = node['branches_out'][0]
            else:
                other = None
            if other is not None and other is not port and other.F != port.F:
                # Égalisation SILENCIEUSE du débit (Σ F = 0 à la jonction). On NE
                # rappelle PAS le callback ici : rappeler le composant synchronement
                # re-déclencherait la loi des nœuds -> BOUCLE INFINIE. Le composant de
                # l'autre côté recalcule à ce débit via sa PROPRE propagation de
                # pression (son callback est déjà armé par l'ordonnanceur).
                other._F = port.F

        # 2. CONSERVATION DU DÉBIT : Débit centre = Σ débits branches
        center_flow = sum(center.F for center in node['center_ports'] if center.F is not None)
        branches_flow = sum(branch.F for branch in node['branches_out'] if branch.F is not None)
        
        if center_flow > 0 and branches_flow > 0:
            flow_imbalance = center_flow - branches_flow
            if abs(flow_imbalance) > 0.001:  # Seuil de tolérance
                if DEBUG_HYDRAULIC_CONNECT:
                    print(f"⚠️  NŒUD KIRCHHOFF: Déséquilibre débit détecté: {flow_imbalance:.3f} kg/s")
                    print(f"   Débit centre: {center_flow:.3f} kg/s")
                    print(f"   Débit branches: {branches_flow:.3f} kg/s")
                
                # SPLITTER : redistribution proportionnelle dans les branches
                if len(node['branches_out']) > 1 and branches_flow > 0:
                    if DEBUG_HYDRAULIC_CONNECT:
                        print("   🔄 SPLITTER: redistribution proportionnelle du débit:")
                    for branch_port in node['branches_out']:
                        if branch_port.F is not None and branch_port.F > 0:
                            ratio = branch_port.F / branches_flow
                            new_flow = center_flow * ratio
                            if DEBUG_HYDRAULIC_CONNECT:
                                print(f"     {branch_port.F:.3f}→{new_flow:.3f} kg/s (ratio: {ratio:.2f})")
                            branch_port._F = new_flow
                
                # COLLECTEUR : ajustement du débit central
                elif len(node['center_ports']) == 1 and len(node['branches_out']) > 1:
                    center_port = node['center_ports'][0]
                    if DEBUG_HYDRAULIC_CONNECT:
                        print(f"   🔄 COLLECTEUR: ajustement débit centre: {center_port.F:.3f}→{branches_flow:.3f} kg/s")
                    center_port._F = branches_flow

        # 3. MÉLANGE (loi de nœud : masse + ÉNERGIE) — ADDITIF, non destructif.
        # Ne s'active que sur un vrai nœud de MÉLANGE : >=2 sources (center_ports)
        # convergent vers le(s) consommateur(s) (branches_out). Le consommateur
        # reçoit F = Σ F_sources et l'enthalpie de MÉLANGE MASSIQUE
        # h_mix = Σ(F_i·h_i) / Σ F_i. N'altère PAS les cas splitter/collecteur
        # ci-dessus, ni les composants qui gèrent leur propre mélange (ex. Valve3Way).
        if len(node['center_ports']) >= 2:
            srcs = [c for c in node['center_ports'] if c.F is not None and c.F > 0]
            tot_F = sum(c.F for c in srcs)
            if tot_F > 0:
                with_h = [c for c in srcs if c.h is not None]
                h_mix = (mixing_enthalpy([c.F for c in with_h], [c.h for c in with_h])
                         if with_h else None)
                for branch_port in node['branches_out']:
                    branch_port._F = tot_F                 # masse : somme des sources
                    if h_mix is not None:
                        branch_port.h = h_mix              # énergie : enthalpie de mélange
                        branch_port.T = None               # invalide T -> recalcul via (P,h)
                        try:
                            branch_port.calculate_properties()
                        except Exception:
                            logging.getLogger(__name__).info("Erreur contournée : noeud : propriétés du mélange non calculées", exc_info=True)
                node['h_mix'] = h_mix
                if DEBUG_HYDRAULIC_CONNECT:
                    print(f"   🔀 MÉLANGE nœud: {len(srcs)} sources -> F={tot_F:.3f} kg/s, "
                          f"h_mix={h_mix}")

    finally:
        delattr(port, '_applying_kirchhoff')

def reset_network():
    """Réinitialise l'état GLOBAL du réseau hydraulique (nœuds de Kirchhoff).

    À appeler entre deux passes de calcul (ex. ré-évaluation d'un graphe de nœuds)
    pour éviter l'ACCUMULATION de connexions/nœuds obsolètes d'une passe à l'autre :
    on vide le registre des nœuds et on détache les ports (node_id, listes de
    connexions, référence croisée). Les callbacks propres des modèles ne sont PAS
    touchés (ils seront ré-enveloppés au prochain Fluid_connect).

    Ne vide que le registre du thread courant (ou de la portée
    `hydraulic_network_scope` en cours) : un calcul mené dans un autre thread
    n'est plus effacé en cours de route.

    Renvoie le nombre de nœuds supprimés.
    """
    with _LOCK:
        return _reset_registry(current_registry())


def _reset_registry(registry):
    n = len(registry)
    seen = set()
    for node in list(registry.values()):
        for port in list(node.get('center_ports', [])) + list(node.get('branches_out', [])):
            if id(port) in seen:
                continue
            seen.add(id(port))
            try:
                port.node_id = None
                port.connected_inlets = []
                port.connected_outlets = []
                if hasattr(port, '_connected_port'):
                    port._connected_port = None
                port._hydraulic_registry = None
            except Exception:
                pass
    # Vidé SUR PLACE : un port encore lié garde une référence valide.
    registry.clear()
    if DEBUG_HYDRAULIC_CONNECT:
        print(f"🧹 reset_network : {n} nœud(s) supprimé(s)")
    return n


def detach_port(port):
    """Détache UN port du réseau hydraulique (loi des nœuds), sans toucher au reste.

    Utilitaire backend GÉNÉRAL (aucune dépendance UI) : à appeler AVANT de
    re-`Fluid_connect` un port d'un modèle PERSISTANT ré-évalué en boucle
    (graphe de nœuds, boucle de simulation temps réel…). Sans cela, rebrancher le
    même port persistant à chaque passe EMPILE des branches dans son nœud
    hydraulique et `_apply_kirchhoff_law` SOMME des débits fantômes
    (F = N × F_source → explosion du débit) et IMBRIQUE les callbacks Kirchhoff.

    Le comportement est identique avec ou sans UI : un script backend qui
    ré-évalue en boucle appelle `detach_port` (ou `reset_network`) de la même
    manière. L'usage CANONIQUE (brancher une fois, `calculate()` N fois) n'en a
    pas besoin et n'est pas affecté.

    Retire le port de son nœud (supprime le nœud s'il n'a plus de source OU plus de
    consommateur), remet à zéro node_id / listes de connexions / référence croisée,
    et détache le callback de réseau (les modèles ré-enveloppent au prochain
    Fluid_connect ; ne PAS détacher un port qui porte un callback propre de modèle,
    ex. Outlet.on_pressure_change).
    """
    if port is None:
        return
    nid = getattr(port, 'node_id', None)
    with _LOCK:
        nodes = _registry_of(port)
        if nid and nid in nodes:
            node = nodes[nid]
            node['center_ports'] = [p for p in node.get('center_ports', []) if p is not port]
            node['branches_out'] = [p for p in node.get('branches_out', []) if p is not port]
            # Un nœud hydraulique n'a de sens qu'avec >=1 source ET >=1 consommateur :
            # sinon on le supprime (évite les nœuds orphelins qui s'accumulent).
            if not node['center_ports'] or not node['branches_out']:
                del nodes[nid]
    try:
        port._hydraulic_registry = None
        port.node_id = None
        port.connected_inlets = []
        port.connected_outlets = []
        if hasattr(port, '_connected_port'):
            port._connected_port = None
        port.callback = None
    except Exception:
        pass


def get_node_info(port):
    """Retourne les informations du nœud hydraulique d'un port."""
    nodes = _registry_of(port)
    if not port.node_id or port.node_id not in nodes:
        return None

    node = nodes[port.node_id]
    return {
        'node_id': port.node_id,
        'inlets': len(node['center_ports']),  # Ports d'entrée (centres)
        'outlets': len(node['branches_out']), # Ports de sortie (branches)
        'pressure': node['pressure'],
        'total_flow_in': sum(center.F for center in node['center_ports'] if center.F is not None),
        'total_flow_out': sum(branch.F for branch in node['branches_out'] if branch.F is not None)
    }