"""Download utilities for bot projects."""

import asyncio
import io
import os
import sys
import tempfile
import zipfile
from pathlib import Path
from textwrap import dedent
from typing import Dict, Optional
from urllib.parse import urlparse

import aiofiles
import aiohttp

from rasa.builder.constants import MAX_BACKUP_SIZE
from rasa.builder.exceptions import ProjectGenerationError


def _get_python_version_content() -> str:
    """Generate .python-version file content with current Python version."""
    return f"{sys.version_info.major}.{sys.version_info.minor}\n"


def _get_pyproject_toml_content(project_id: str) -> str:
    """Generate pyproject.toml file content."""
    return dedent(
        f"""
        [project]
        name = "{project_id}"
        version = "0.1.0"
        description = "Add your description for your Rasa bot here"
        readme = "README.md"
        dependencies = ["rasa-pro>=3.16"]
        requires-python = ">={sys.version_info.major}.{sys.version_info.minor}"
        """
    )


def _get_readme_content() -> str:
    """Generate README.md file content with basic instructions."""
    return dedent(
        """
        # Rasa Assistant

        This is your Rasa assistant project. Below are the basic commands to
        get started.

        ## Prerequisites
        Make sure you have [uv](https://docs.astral.sh/uv/) installed, and set
        your Rasa license in the `RASA_LICENSE` environment variable.

        ## Training the Assistant

        To train your assistant with the current configuration and training data:

        ```bash
        uv run rasa train
        ```

        This will create a package in the `builds/` directory.

        ## Testing the Assistant

        To test your assistant interactively in the command line:

        ```bash
        uv run rasa inspect
        ```

        ## Running the Assistant

        To start the Rasa server:

        ```bash
        uv run rasa run
        ```

        The server will be available at `http://localhost:5005`.

        ## Project Structure

        - `config.yml` - Configuration for your NLU pipeline and policies
        - `domain.yml` - Defines intents, entities, slots, responses, and actions
        - `data/` - Flows of your bot
        - `actions/` - Custom action code (if any)

        ## Next Steps

        1. Customize your domain and flows
        2. Train your model with `rasa train`
        3. Test your assistant with `rasa inspect`
        4. Deploy your assistant with `rasa run`

        For more information, visit the [Rasa documentation](https://rasa.com/docs/).
        """
    )


def create_bot_project_zip(
    bot_files: Dict[str, Optional[str]], project_id: str
) -> bytes:
    """Create a zip archive containing bot files and additional project files.

    The zip is uploaded to an external training service, so it carries only the
    bot files: no `.git` directory, no copilot database and no license.

    Args:
        bot_files: Dictionary mapping file names to their content
        project_id: Name of the project for pyproject.toml

    Returns:
        bytes: The zip archive data
    """
    zip_buffer = io.BytesIO()

    with zipfile.ZipFile(
        zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED
    ) as zip_file:
        for filename, content in bot_files.items():
            if content is not None:
                zip_file.writestr(filename, content)

        zip_file.writestr(".python-version", _get_python_version_content())
        zip_file.writestr("pyproject.toml", _get_pyproject_toml_content(project_id))
        zip_file.writestr("README.md", _get_readme_content())

    zip_buffer.seek(0)
    return zip_buffer.getvalue()


def validate_s3_url(url: str) -> None:
    """Validate that the URL is from an expected S3 domain for security.

    Args:
        url: The URL to validate

    Raises:
        ValueError: If the URL is not from an expected S3 domain
    """
    parsed = urlparse(url)
    hostname = parsed.hostname

    if not hostname:
        raise ValueError("URL must have a valid hostname")

    hostname = hostname.lower()
    if not ("s3" in hostname and hostname.endswith(".amazonaws.com")):
        raise ValueError(f"URL must be from an AWS S3 domain, got: {hostname}")


async def download_backup_from_url(url: str) -> str:
    """Download backup file from presigned URL to a temporary file.

    Args:
        url: Presigned URL to download from

    Returns:
        Path to the downloaded temporary file

    Raises:
        ProjectGenerationError: If download fails or file is too large
    """
    # Validate URL for security
    validate_s3_url(url)

    # Create temporary file path (using mktemp for path only, not creating the file)
    temp_file_fd, temp_file_path = tempfile.mkstemp(suffix=".tar.gz")
    os.close(temp_file_fd)  # Close the file descriptor immediately

    try:
        timeout = aiohttp.ClientTimeout(total=60)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.get(url) as response:
                if response.status != 200:
                    raise ProjectGenerationError(
                        f"Failed to download backup from presigned URL. "
                        f"HTTP {response.status}: {response.reason}",
                        attempts=1,
                    )

                # Check content length if available
                content_length = response.headers.get("Content-Length")
                if content_length and int(content_length) > MAX_BACKUP_SIZE:
                    raise ProjectGenerationError(
                        f"Backup file too large "
                        f"({content_length} bytes > {MAX_BACKUP_SIZE} bytes). "
                        f"Please provide a smaller backup file.",
                        attempts=1,
                    )

                # Stream download to file using async file operations
                downloaded_size = 0
                async with aiofiles.open(temp_file_path, "wb") as f:
                    async for chunk in response.content.iter_chunked(8192):
                        downloaded_size += len(chunk)

                        # Check size limit during download
                        if downloaded_size > MAX_BACKUP_SIZE:
                            raise ProjectGenerationError(
                                f"Backup file too large "
                                f"({downloaded_size} bytes > {MAX_BACKUP_SIZE} bytes).",
                                attempts=1,
                            )

                        await f.write(chunk)

                return temp_file_path

    except ProjectGenerationError:
        # Clean up temp file and re-raise ProjectGenerationError as-is
        try:
            Path(temp_file_path).unlink(missing_ok=True)
        except Exception:
            pass
        raise
    except asyncio.TimeoutError:
        error_message = "Download timeout: Presigned URL may have expired."
    except aiohttp.ClientError as exc:
        error_message = f"Network error downloading backup: {exc}"
    except Exception as exc:
        error_message = f"Unexpected error downloading backup: {exc}"

    # Clean up temp file and raise error
    try:
        Path(temp_file_path).unlink(missing_ok=True)
    except Exception:
        pass
    raise ProjectGenerationError(error_message, attempts=1)
