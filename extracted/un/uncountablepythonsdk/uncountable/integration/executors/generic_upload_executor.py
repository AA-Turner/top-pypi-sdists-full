from typing import override

from uncountable.integration.executors.remote_file_upload import (
    upload_remote_directory_files,
)
from uncountable.integration.job import Job, JobArguments
from uncountable.types.generic_upload_t import (
    GenericRemoteDirectoryScope,
    GenericUploadStrategy,
    RemoteFileArchiveMode,
)
from uncountable.types.job_definition_t import GenericUploadDataSource, JobResult


class GenericUploadJob(Job[None]):
    def __init__(
        self,
        data_source: GenericUploadDataSource,
        remote_directories: list[GenericRemoteDirectoryScope],
        upload_strategy: GenericUploadStrategy,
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
            archive_mode=RemoteFileArchiveMode.LEAVE_IN_PLACE
            if self.upload_strategy.skip_moving_files
            else RemoteFileArchiveMode.MOVE_TO_ARCHIVE,
        )

        for destination in self.upload_strategy.destinations:
            for file_id in file_ids:
                args.batch_processor.invoke_uploader(
                    file_id=file_id,
                    uploader_key=self.upload_strategy.uploader_key,
                    destination=destination,
                )

        return JobResult(success=True)
