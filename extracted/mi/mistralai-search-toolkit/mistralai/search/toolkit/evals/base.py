class BaseEvaluator:
    """Base class for RAG system evaluators."""

    def __init__(self, k_values: list[int] | None = None):
        """
        Initialize the base evaluator.

        Args:
            k_values: List of k values for metrics calculation (e.g., [1, 5, 10])
        """
        self.k_values = k_values or [1, 3, 5, 10]
