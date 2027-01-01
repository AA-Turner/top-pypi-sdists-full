from typing import Any

from mistralai.search.toolkit.ingestion.progress.models import ProgressCallback, ProgressInfo


class TqdmProgressCallback:
    def __init__(self) -> None:
        try:
            from tqdm import tqdm as TqdmBar

            self.pbar: TqdmBar[Any] | None = None
        except ImportError:
            raise ImportError("tqdm is required for TqdmProgressCallback. Install it with: uv add tqdm")

    def __call__(self, progress: ProgressInfo) -> None:
        if self.pbar is None:
            from tqdm import tqdm

            self.pbar = tqdm(total=progress.total_documents, unit="doc")

        self.pbar.n = progress.processed_documents
        self.pbar.set_postfix(
            {
                "chunks": progress.chunks_processed,
                "errors": progress.processed_documents_errored,
            }
        )
        self.pbar.refresh()

        if progress.processed_documents >= progress.total_documents:
            self.pbar.close()


def create_tqdm_progress_callback() -> ProgressCallback:
    return TqdmProgressCallback()
