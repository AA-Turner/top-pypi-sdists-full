from abc import ABC, abstractmethod
from typing import Any, List


class LLMServingABC(ABC):
    """Base interface for model and API serving implementations used by operators."""

    @abstractmethod
    def generate_from_input(
        self,
        user_inputs: List[str],
        system_prompt: str,
    ) -> List[str]:
        """Generate outputs for the supplied inputs."""
        pass

    @abstractmethod
    def start_serving(self):
        """Start the serving implementation."""
        pass

    @abstractmethod
    def cleanup(self):
        """Release resources owned by the serving implementation."""
        pass

    def load_model(self, model_name_or_path: str, **kwargs: Any):
        """Optionally load a model for serving."""
        raise NotImplementedError(
            "This method should be implemented by subclasses."
        )
