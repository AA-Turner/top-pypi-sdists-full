from mistralai.evaluations import Mistral


def initialize_mistral_client() -> Mistral:
    # The API key is read from the MISTRAL_API_KEY environment variable.
    return Mistral()
