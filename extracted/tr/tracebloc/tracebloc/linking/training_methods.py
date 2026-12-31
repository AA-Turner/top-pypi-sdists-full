"""TrainingPlanMethods: part of the LinkModelDataset facade (RFC-0348 D.5).

The public methods are reached through ``LinkModelDataset``, which composes
this mixin; they read and write the facade's own attributes."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

from tracebloc.console.logger import say
from tracebloc.utils.staging import staging_dir

if TYPE_CHECKING:
    from tracebloc.training.callbacks import CallbackConfig
    from tracebloc.training.features import FeatureConfig
    from tracebloc.training.lora import LoraConfig
    from tracebloc.training.lora_validation import LoraValidator
    from tracebloc.training.loss import LossFunctionConfig
    from tracebloc.training.plan import TrainingPlan
    from tracebloc.training.summary import TrainingSummary


class TrainingPlanMethods:
    """Training-side plan setters of :class:`LinkModelDataset`: seed, name, objective,
    batch size, epochs, cycles, optimizer, aggregation, learning rate, loss,
    layer freezing, callbacks, feature interaction and LoRA.
    """

    # The facade's state these setters read and write; LinkModelDataset sets it.
    _callbacks_cfg: CallbackConfig
    _category: Any
    _features: FeatureConfig
    _framework: Any
    _lora: LoraConfig
    _lora_explicit: bool
    _lora_validator_cfg: LoraValidator
    _loss_cfg: LossFunctionConfig
    _plan: TrainingPlan
    _summary_cfg: TrainingSummary
    tmp_path: str

    if TYPE_CHECKING:  # defined on LinkModelDataset

        def _print_error(self, method: str, error: object) -> None: ...

        def _remove_error_method(self, method: str) -> None: ...

    def seed(self, seed: int) -> None:
        """
        Non-negative integer RNG seed for reproducible runs, at most 2147483647.
        ``bool`` is rejected (it is not a meaningful seed).
        default: 0 (no fixed seed)
        example: trainingObject.seed(42)
        """
        self._plan.seed(seed)

    def experiment_name(self, name: str) -> None:
        """
        String.
        Name of the experiment
        example:trainingObject.experiment_name('Classifying manufacturing defects')
        """
        self._plan.experiment_name(name)

    def objective(self, objective: str) -> None:
        """
        String.
        Objective of the experiment
        example:trainingObject.objective('Classify images using Convolutional Neural Networks (specifically, VGG16)
        pre-trained on the ImageNet dataset with PyTorch.')
        """
        self._plan.objective(objective)

    def batch_size(self, batch_size: int) -> None:
        """The run's batch size; the model file's ``batch_size`` is the default."""
        if self._plan.batch_size(batch_size):
            self._batch_size = batch_size
            self._batch_explicit = True

    def epochs(self, epochs: int) -> None:
        """
        Integer.
        Number of epochs to train the model.
        An epoch is an iteration over the entire data provided.
        Note that in conjunction with initial_epoch, epochs is to be understood as "final epoch".
        The model is not trained for a number of iterations given by epochs,
        but merely until the epoch of index epochs is reached.
        example: trainingObject.epochs(100)
        default: 1, trained in each cycle
        """
        self._plan.epochs(epochs)

    def cycles(self, cycles: int) -> None:
        """
        Set number of cycles
        parameters: integer type values.
        example: trainingObject.cycles(10)
        default: by task, for example 20 for image classification and 8 for text
        classification; get_training_plan() shows it
        """
        self._plan.cycles(cycles)

    def validation_split(self, validation_split: float) -> None:
        """
        Float. Fraction of the data reserved for validation: at most 0.5, and at
        least the dataset's own minimum, which a refused value's message names.
        example: trainingObject.validation_split(0.2)
        default: 0.1, or the dataset's minimum where that is higher
        """
        self._plan.validation_split(validation_split)

    def optimizer(self, optimizer: str) -> None:
        """
        String (name of optimizer)
        example: trainingObject.optimizer('rmsprop')
        supported optimizers: ["adam", "adamw", "rmsprop", "sgd", "adadelta", "adagrad", "adamax"] for pytorch
        default: 'adamw' for the text (NLP) categories, 'sgd' otherwise
        """
        self._plan.optimizer(optimizer)

    def aggregation_strategy(self, strategy: str, **hyperparameters: Any) -> None:
        """
        Select the federated averaging strategy for this experiment, with
        optional per-strategy hyperparameters passed as keyword arguments.

        examples:
            trainingObject.aggregation_strategy('fedavg')
            trainingObject.aggregation_strategy('fedmedian')
            trainingObject.aggregation_strategy('fedtrimmedavg', beta=0.3)
            trainingObject.aggregation_strategy('krum', num_byzantine=2,
                                                num_clients_to_keep=3)
            trainingObject.aggregation_strategy('fedprox', proximal_mu=0.01)
            trainingObject.aggregation_strategy('fedadam', eta=0.01, tau=1e-3)

        supported strategies: ['fedavg', 'fedmedian', 'fedtrimmedavg', 'krum',
        'fedprox', 'fedadam', 'fedyogi', 'fedadagrad']
        hyperparameters:
            fedtrimmedavg -> beta
            krum          -> num_byzantine, num_clients_to_keep
            fedprox       -> proximal_mu
            fedadam/fedyogi/fedadagrad -> eta, beta_1, beta_2, tau
        Unset hyperparameters use the averaging service's defaults.
        default: 'fedavg'
        """
        self._plan.aggregation_strategy(strategy, **hyperparameters)

    def learning_rate(self, learning_rate: dict[str, Any]) -> None:
        """
        Set a constant learning rate by passing a dictionary.
        default: constant 5e-05 for the text (NLP) categories, 0.001 otherwise
        parameters: value
        example: trainingObject.learning_rate({'type': 'constant', 'value': 0.0001})

        Note: 'adaptive' and 'custom' learning-rate types are not supported for
        PyTorch — a warning is emitted and training keeps the current constant
        learning rate: the last one set, or the default.
        """
        self._plan.learning_rate(learning_rate)

    def _loss_config(self) -> LossFunctionConfig:
        """Lazily construct (and cache) the loss coordinator.

        Lazy — unlike the eagerly-composed sub-objects in ``__init__`` — so
        that bare ``LinkModelDataset.__new__`` facades (the loss unit tests
        build these) can reach the loss subsystem without running the full
        ``__init__`` chain. The coordinator is stateless (it reads the facade
        live through ``_FacadePrivates``), so construction timing is
        unobservable.
        """
        try:
            return self._loss_cfg
        except AttributeError:
            from tracebloc.training.loss import LossFunctionConfig

            self._loss_cfg = LossFunctionConfig(facade=self)
            return self._loss_cfg

    def _summary(self) -> TrainingSummary:
        """Lazily construct (and cache) the plan-rendering coordinator.

        Lazy — like ``_loss_config`` — so bare ``__new__`` facades reach it
        without the full ``__init__`` chain. Stateless (reads the facade live
        through ``_FacadePrivates``), so construction timing is unobservable.
        """
        try:
            return self._summary_cfg
        except AttributeError:
            from tracebloc.training.summary import TrainingSummary

            self._summary_cfg = TrainingSummary(facade=self)
            return self._summary_cfg

    def _lora_validator(self) -> LoraValidator:
        """Lazily construct (and cache) the LoRA validation coordinator.

        Lazy — like ``_loss_config`` / ``_summary`` — so bare ``__new__``
        facades reach it without the full ``__init__`` chain. Stateless (reads
        the facade live through ``_FacadePrivates``), so timing is unobservable.
        """
        try:
            return self._lora_validator_cfg
        except AttributeError:
            from tracebloc.training.lora_validation import LoraValidator

            self._lora_validator_cfg = LoraValidator(facade=self)
            return self._lora_validator_cfg

    def _link_num_feature_points(self) -> Any:
        """The model's ``num_feature_points`` for a link-time re-validation
        handler (LoRA / custom-loss smoke-train). Logic lives on
        :class:`~tracebloc.training.loss.LossFunctionConfig`; this stays a
        facade private because the LoRA re-validation path calls it too.
        """
        # LossFunctionConfig's name-mangled private, which pyright does not resolve.
        return self._loss_config()._LossFunctionConfig__link_num_feature_points()  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownVariableType]

    def _materialize_custom_loss_file(self, value: object) -> str | None:
        """Write the user's custom loss to ``tmp_path/loss.py`` as
        ``Custom_loss``. Logic lives on
        :class:`~tracebloc.training.loss.LossFunctionConfig`.
        """
        # LossFunctionConfig's name-mangled private, which pyright does not resolve.
        return self._loss_config()._LossFunctionConfig__materialize_custom_loss_file(  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownVariableType]
            value
        )

    def loss_function(self, loss_function: dict[str, Any], keep_custom: bool = False) -> None:
        """
        Set the loss function.

        Parameters: String type values or custom loss function.

        Default for image classification: {'type': 'standard', 'value': 'crossentropy'}.
        A model that already ends in a softmax or sigmoid starts with 'mse'.

        With keep_custom=True, a training that has a custom loss (the loss.py
        beside your model file) keeps it when this call names the task's default
        loss. Any other loss replaces it.

        Set standard loss functions like this:
        Example: `trainingObject.loss_function({'type': 'standard', 'value': 'crossentropy'})`

        Supported loss functions for PyTorch:
        - General: ['crossentropy', 'mse', 'l1']
        - Time Series Forecasting: ['mse', 'l1']
        - Time Series Classification: ['crossentropy']
        - Text Classification: ['crossentropy']
        - Tabular Classification: ['mse', 'crossentropy', 'binarycrossentropy']

        Set a custom loss function like this:
        Example:
        ```python
        def custom_mse(y_true, y_pred):
            # Calculate squared difference between target and predicted values
            loss = torch.square(y_pred - y_true)  # (batch_size, 2)

            # Multiply the values with weights along the batch dimension
            loss = loss * torch.tensor([0.3, 0.7])  # (batch_size, 2)

            # Sum both loss values along the batch dimension
            loss = torch.sum(loss, axis=1)  # (batch_size,)
            return loss

        trainingObject.loss_function({'type': 'custom', 'value': custom_mse})

        """
        with staging_dir() as self.tmp_path:
            self._loss_config().loss_function(loss_function, keep_custom)

    def layers_freeze(self, layers_freeze: list[Any]) -> None:
        """
        Unsupported. The pytorch engine does not freeze layers by name, so this
        setter cannot apply and ``start()`` refuses if it is called. Remove the
        call to configure a valid plan.
        """
        # Refuse through the accumulator: the old path printed and
        # then cleared the error, so start() proceeded and nothing was frozen.
        self._print_error(
            "layers_freeze",
            f"layers_freeze:not supported on {self._framework}; the engine does "
            "not freeze layers by name; remove the call before start()\n",
        )

    def terminate_on_nan_callback(self) -> None:
        """
        Callback that terminates training when a NaN loss is encountered.
        example: trainingObject.terminate_on_nan_callback()
        """
        self._callbacks_cfg.terminate_on_nan_callback()

    def model_checkpoint_callback(self, monitor: str, save_best_only: bool) -> None:
        """
        Callback to save the model weights. parameters: monitor: Quantity to be monitored, save_best_only:  if
        save_best_only=True, it only saves when the model is considered the "best" and the latest best model
        according to the quantity monitored will not be overwritten. example: trainingObject.model_checkpoint_callback(
        'val_loss', True)
        """
        self._callbacks_cfg.model_checkpoint_callback(monitor, save_best_only)

    def early_stop_callback(self, monitor: str, patience: int) -> None:
        """
        Stop training when a monitored metric has stopped improving.
        parameters: monitor: Quantity to be monitored,
                                patience: Number of epochs with no improvement after which training will be stopped,
                                0 or more.
        example: trainingObject.early_stop_callback('loss', 10)


        """
        self._callbacks_cfg.early_stop_callback(monitor, patience)

    def reduce_lr_callback(
        self,
        monitor: str,
        factor: float,
        patience: int,
        min_delta: float = 1e-4,
    ) -> None:
        """
        Reduce learning rate when a metric has stopped improving. parameters: monitor: Quantity to be monitored,
        factor: factor by which the learning rate will be reduced, between 0 and 1. new_lr = lr * factor. patience:
        number of epochs with no improvement after which learning rate will be reduced, 0 or more. min_delta: threshold
        for measuring the new optimum, to only focus on significant changes, 0 or more.
        example: trainingObject.reduce_lr_callback('loss', 0.1, 10, 0.0001)
        """
        self._callbacks_cfg.reduce_lr_callback(monitor, factor, patience, min_delta)

    def get_features(self) -> None:  # pragma: no cover
        self._features.get_features()

    def feature_interaction(self, spec: dict[str, Any]) -> None:
        """
        Create new feature and provide both feature name and its interaction method
        Examples:
        - For basic interactions: {'feature1': feature1, 'feature2': feature2, 'method': method}
        - For single feature methods: {'feature1': feature1, 'method': 'outlier simulation'}
        - For include/exclude lists: {'feature_list': [feature1, feature2, ...], 'method': 'include'/'exclude'}
        """
        self._features.feature_interaction(spec)

    def enable_lora(self, lora_enable: bool = False) -> None:
        """
        Turn LoRA on or off; a converted model over 300M parameters starts on.
        parameters: True or False. Without an argument it turns LoRA off.
        example: trainingObject.enable_lora(True)
        """
        from tracebloc.training.lora import LORA_CATEGORIES

        if self._category not in LORA_CATEGORIES:
            say(
                "Operation not allowed. LoRA is only supported for NLP models "
                "(text_classification, token_classification, "
                "sentence_pair_classification, multi_label_text_classification, "
                "text_regression, masked_language_modeling, "
                "causal_language_modeling, seq2seq, embeddings).",
                level=logging.ERROR,
            )
            return
        if not isinstance(lora_enable, bool):  # pyright: ignore[reportUnnecessaryIsInstance] - a user's value
            self._print_error(
                "enable_lora",
                "enable_lora: must be True or False, "
                f"got {type(lora_enable).__name__}\n",
            )
            return
        self._lora.enable_lora(lora_enable)
        self._lora_explicit = True
        self._remove_error_method("enable_lora")

    def set_lora_parameters(
        self, lora_r: int, lora_alpha: int, lora_dropout: float, q_lora: bool
    ) -> None:
        """
        Set parameters related to LoRA.

        Parameters:
        - lora_r (int): The rank for the LoRA layer. Must be a positive integer.
        - lora_alpha (int): The scaling factor alpha for LoRA. Must be a positive integer.
        - lora_dropout (float): The dropout rate for LoRA layers. Must be a float between 0 and 1.
        - q_lora (bool): Whether to enable or disable Q LoRA.

        Examples:
            trainingObject.set_lora_parameters(16, 32, 0.05, False)

        Defaults:
            lora_r: 8, lora_alpha: 16, lora_dropout: 0.05, q_lora: False
        """
        with staging_dir() as self.tmp_path:
            self._lora_validator().set_lora_parameters(
                lora_r, lora_alpha, lora_dropout, q_lora
            )
