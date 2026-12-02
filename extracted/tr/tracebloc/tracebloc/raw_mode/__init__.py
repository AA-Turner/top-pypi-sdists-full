"""Raw mode, the SDK half: check a model that brings its own data preparation.

RFC-0243 D9 (backend#5679). A model trained outside tracebloc ships its own
preparation, e.g. a fitted scikit-learn ``Pipeline`` (imputer + encoder +
scaler + estimator), and declares it in the model file::

    DATA_PREPARATION = "model"

The backend reads that declaration at an inference-only Start and tells the
engine, which then gives the model the test table's RAW columns
(tracebloc/tracebloc-engine#1639):

* input: a ``pandas.DataFrame`` of every dataset column except the label, by
  name, in the dataset schema's order, as stored (raw dtypes, categoricals as
  strings, missing values as NaN);
* output, classification: class NAMES (the dataset's labels) or platform class
  INDICES; output, regression: the target in its original units.

The fitted estimator lives in the pickled weights, which the backend never
unpickles, so the checks that need it run here, at the dataset link, before
anything is started:

* columns: the columns the model was fitted on (``feature_names_in_``) must all
  be among the dataset's non-label columns, since the engine passes them by
  name. A model fitted on a numpy array names none, and is refused;
* classes (classification): the model's ``classes_`` must be the dataset's
  class names, or all platform class indices, as the engine maps them.

That is the scikit-learn tabular pair (tabular classification and regression on
``sklearn``: scikit-learn, xgboost, lightgbm). The other pairs the engine runs
raw have their own checks, each the strongest that can run before Start:
PyTorch tabular and time series in :mod:`tracebloc.raw_mode.torch_checks` (the model's
own ``preprocess`` / forward called on synthetic rows built from the schema),
time-to-event on lifelines and scikit-survival in
:mod:`tracebloc.raw_mode.survival` (the fitted covariates). Any other pair
(PyTorch time-to-event among them) is the platform's to accept or refuse at
Start.

The package (RFC-0348 C.2): ``declaration`` (the model file's
``DATA_PREPARATION``), ``pairs`` (the tasks run raw), ``fitted_model`` (the
weights, unpickled), ``schema`` (the dataset's columns), ``classes`` (class
mapping), ``sklearn_check``, ``torch_checks`` with ``frame_recording`` and
``seed_prefixes``, ``survival``, and ``link_check`` (the link's raw-mode step).
RFC-0348 E.4 removed the re-exports this package and the old
``tracebloc.raw_mode_frame``, ``raw_mode_seed``, ``raw_mode_survival`` and
``raw_mode_torch`` modules carried: import each name from the module named
for its concept.
"""
