from typing import override

from uncountable.integration.executors.remote_file_upload import (
    upload_remote_directory_files,
)
from uncountable.integration.job import Job, JobArguments
from uncountable.types.data_pipeline_t import DataPipelineSourceUploadedFiles
from uncountable.types.generic_upload_t import (
    DataPipelineUploadStrategy,
    GenericRemoteDirectoryScope,
)
from uncountable.types.job_definition_t import GenericUploadDataSource, JobResult


class GenericDataPipelineUploadJob(Job[None]):
    def __init__(
        self,
        *,
        data_source: GenericUploadDataSource,
        remote_directories: list[GenericRemoteDirectoryScope],
        upload_strategy: DataPipelineUploadStrategy,
    ) -> None:
        super().__init__()
        self.remote_directories = remote_directories
        self.upload_strategy = upload_strategy
        self.data_source = data_source

    @property
    @override
    def payload_type(self) -> type[None]:
        return type(None)

    @override
    def run_outer(self, args: JobArguments) -> JobResult:
        file_ids = upload_remote_directory_files(
            args=args,
            data_source=self.data_source,
            remote_directories=self.remote_directories,
            archive_mode=self.upload_strategy.archive_mode,
        )

        for file_id in file_ids:
            args.batch_processor.invoke_data_pipeline(
                source=DataPipelineSourceUploadedFiles(file_ids=[file_id]),
                match_strategy=self.upload_strategy.match_strategy,
            )

        return JobResult(success=True)
