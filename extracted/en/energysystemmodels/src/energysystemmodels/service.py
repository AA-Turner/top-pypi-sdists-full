"""Façade de service : point d'entrée unique d'une application hôte.

Pensée pour être appelée depuis une API web (une vue Django, par exemple), une
file de tâches ou un script, sans rien supposer du framework :

* **entrée** : un dictionnaire, ou son texte JSON (``str``/``bytes``) — un
  modèle ``energysystemmodels.system`` (``SystemModel.to_dict()``) ou une
  scène PyqtSimulator telle qu'enregistrée par l'interface ;
* **sortie** : un dictionnaire sérialisable en JSON **strict**
  (``json.dumps(..., allow_nan=False)``) : ni NaN, ni infini, ni type numpy ;
* **erreurs** : une seule classe, `ServiceError`, qui porte un ``code`` stable.
  Une erreur, c'est une requête que l'on ne peut pas calculer (texte illisible,
  modèle invalide, modèle trop gros) ; un calcul qui ne converge pas n'en est
  PAS une : c'est un résultat, de statut ``not_converged`` ou ``failed``, avec
  son résidu mesuré.

Garanties vérifiées par ``test/Core/test_service_facade.py`` :

* importer ce module ne charge ni PyQt ni ``matplotlib.pyplot`` (invariant n.5) ;
* ``solve`` n'écrit rien sur la sortie standard ;
* ``solve`` est réentrant : des appels simultanés depuis plusieurs fils
  d'exécution rendent exactement les résultats des appels successifs (le
  chemin nodal ne touche pas l'état global de ``ThermodynamicCycles.Connect``).

Ce module n'ajoute aucun calcul : il traduit, appelle `NodalNetworkSolver`,
et met le résultat en forme.
"""

from __future__ import annotations

import json
import math
from typing import Any, Mapping, Optional, Union

from .domain import SCHEMA_NAME as MODEL_SCHEMA, SystemModel
from .results import SolveRequest, SolveStatus
from .serialization import RESULT_SCHEMA, RESULT_SCHEMA_VERSION, result_to_dict

SERVICE_VERSION = "1.0"

#: format d'entrée « scène PyqtSimulator » (fichier .json de l'interface)
PYQTSIMULATOR_FORMAT = "pyqtsimulator-v1"


class ServiceError(ValueError):
    """Requête qu'on ne peut pas calculer. ``code`` est stable (à mapper sur
    un statut HTTP par l'hôte) :

    * ``invalid_json``   — texte JSON illisible ;
    * ``invalid_payload``— ni modèle ni scène reconnaissable ;
    * ``invalid_model``  — modèle reconnu mais incohérent ou non traduisible
      (composant inconnu, té sans entrée, fluides incompatibles...) ;
    * ``too_large``      — plus de composants que la limite fixée par l'hôte.
    """

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self) -> dict:
        return {"error": self.code, "message": self.message}


def to_json_safe(value: Any) -> Any:
    """Copie de `value` sérialisable en JSON strict : NaN et infinis -> None,
    scalaires numpy -> float/int/bool, tuples -> listes, clés -> str."""
    if isinstance(value, Mapping):
        return {str(k): to_json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [to_json_safe(v) for v in value]
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return value
    item = getattr(value, "item", None)          # scalaire numpy
    if callable(item) and not isinstance(value, float):
        try:
            return to_json_safe(item())
        except (TypeError, ValueError):
            pass
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return str(value)
    return f if math.isfinite(f) else None


def parse_model(payload: Union[str, bytes, Mapping[str, Any]]) -> SystemModel:
    """`SystemModel` d'un modèle ``energysystemmodels.system`` ou d'une scène
    PyqtSimulator, donné en dictionnaire ou en texte JSON."""
    if isinstance(payload, (bytes, bytearray)):
        try:
            payload = payload.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ServiceError("invalid_json", "texte non UTF-8 : %s" % exc) from exc
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except ValueError as exc:
            raise ServiceError("invalid_json", "JSON illisible : %s" % exc) from exc
    if not isinstance(payload, Mapping):
        raise ServiceError("invalid_payload",
                           "un objet JSON est attendu, pas %s" % type(payload).__name__)
    if "components" in payload:
        try:
            return SystemModel.from_dict(payload)
        except Exception as exc:
            raise ServiceError("invalid_model", "modèle %s invalide : %s"
                               % (MODEL_SCHEMA, exc)) from exc
    if "nodes" in payload and "edges" in payload:
        from .adapters.legacy_pyqt import legacy_scene_to_model
        try:
            return legacy_scene_to_model(payload).model
        except Exception as exc:
            raise ServiceError("invalid_model", "scène PyqtSimulator invalide : %s"
                               % exc) from exc
    raise ServiceError("invalid_payload",
                       "ni modèle (clé « components ») ni scène PyqtSimulator "
                       "(clés « nodes » et « edges »)")


def solve(payload: Union[str, bytes, Mapping[str, Any]], *,
          tolerance: Optional[float] = None,
          max_components: Optional[int] = None) -> dict:
    """Résout un réseau hydraulique / aéraulique en régime permanent (solveur
    nodal) et rend un dictionnaire JSON strict au schéma
    ``energysystemmodels.solve_result``.

    ``tolerance`` : résidu maximal admis (défaut du solveur : 1e-8).
    ``max_components`` : limite fixée par l'hôte, au-delà ``too_large``.
    Lève `ServiceError` pour une requête incalculable ; un calcul non
    convergé rend son résultat, statut et résidu mesuré compris.
    """
    from .adapters.nodal_network import NodalNetworkSolver

    model = parse_model(payload)
    if max_components is not None and len(model.components) > int(max_components):
        raise ServiceError("too_large", "%d composants pour une limite de %d"
                           % (len(model.components), int(max_components)))
    options = {}
    if tolerance is not None:
        options["nodal_tolerance"] = float(tolerance)
    result = NodalNetworkSolver().solve(SolveRequest.create(model, options=options))
    if result.status is SolveStatus.INVALID_MODEL:
        raise ServiceError("invalid_model", result.message or "modèle non traduisible")
    out = to_json_safe(result_to_dict(result))
    out["service_version"] = SERVICE_VERSION
    out["solver"] = "nodal"
    return out


def capabilities() -> dict:
    """Ce que le service sait calculer (pour une route de découverte)."""
    from .adapters.legacy_pyqt import LEGACY_OPCODE_TYPES
    return {
        "service_version": SERVICE_VERSION,
        "solvers": ["nodal"],
        "input_formats": [MODEL_SCHEMA, PYQTSIMULATOR_FORMAT],
        "result_schema": {"name": RESULT_SCHEMA, "version": RESULT_SCHEMA_VERSION},
        "statuses": [s.value for s in SolveStatus],
        "component_types": sorted(set(LEGACY_OPCODE_TYPES.values())),
        "error_codes": ["invalid_json", "invalid_payload", "invalid_model", "too_large"],
    }


__all__ = ["ServiceError", "SERVICE_VERSION", "capabilities", "parse_model",
           "solve", "to_json_safe"]
