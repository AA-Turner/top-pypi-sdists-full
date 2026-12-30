"""The File record: a file a run, experiment, project, paper or shared folder holds."""

from .file import AnchorLevel, Artifact, ArtifactStatus, File
from .vocabulary import ArtifactKind, FileDisk, FileStorage

__all__ = ["AnchorLevel", "Artifact", "ArtifactKind", "ArtifactStatus", "File", "FileDisk", "FileStorage"]
