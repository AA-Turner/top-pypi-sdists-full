from opentelemetry import metrics

from mistralai.search.toolkit.instrumentation import Counter, Histogram, MeterLike


class EmbedderInstrumentation:
    input_tokens_counter: Counter
    single_call_latency_histogram: Histogram
    call_latency_histogram: Histogram

    def __init__(self, meter: MeterLike | None = None) -> None:
        self.meter: MeterLike = meter if meter is not None else metrics.get_meter(__name__)
        self._init_instruments()

    def _init_instruments(self) -> None:
        self.input_tokens_counter = Counter(
            meter=self.meter,
            name="embeddings_input_tokens_counter",
            unit="1",
            description="The number of input tokens embedded",
        )

        self.single_call_latency_histogram = Histogram(
            meter=self.meter,
            name="embeddings_single_call_latency",
            unit="ms",
            description="The latency of a single embedding call",
        )

        self.call_latency_histogram = Histogram(
            meter=self.meter,
            name="embeddings_call_latency",
            unit="ms",
            description=(
                "The latency of the overall embeddings call that can be split into multiple single calls to the API"
            ),
        )
