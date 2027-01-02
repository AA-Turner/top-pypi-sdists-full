import logging
import os
import pathlib
import shutil
import sqlite3
import tempfile

logger = logging.getLogger(__name__)

BASE_DIR = pathlib.Path(__file__).resolve().parent
INTERNAL_ISIN_DB_PATH = BASE_DIR / "isin.db"


def _seed_db(candidate: pathlib.Path) -> bool:
    """Seed ``candidate`` with a copy of the bundled DB.

    Copies to a temp file in the destination directory then atomically renames
    it into place, so a partially written DB is never observed. Returns ``True``
    on success; logs a warning and returns ``False`` if the destination is not
    writable.
    """
    try:
        candidate.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(prefix="isin.db.", suffix=".tmp", dir=str(candidate.parent))
        os.close(fd)
        try:
            shutil.copyfile(INTERNAL_ISIN_DB_PATH, tmp)
            # mkstemp creates the file readable by its owner only.
            shutil.copymode(INTERNAL_ISIN_DB_PATH, tmp)
            os.replace(tmp, candidate)
        except BaseException:
            # Don't leave a partial ~50 MB copy behind (e.g. on a full disk).
            pathlib.Path(tmp).unlink(missing_ok=True)
            raise
        return True
    except OSError as e:
        logger.warning(
            "CASPARSER_ISIN_DB is set to %r but could not be seeded (%s); "
            "falling back to bundled database at %s",
            str(candidate),
            e,
            INTERNAL_ISIN_DB_PATH,
        )
        return False


def get_isin_db_path() -> pathlib.Path:
    """
    Resolve the ISIN database path.

    Order of precedence:

    1. ``CASPARSER_ISIN_DB`` env var. If the path does not yet exist it is
       seeded with a copy of the bundled DB (parent directories are created as
       needed), so the parent app can point at a writable location on first run
       and have ``--update`` refresh it in place thereafter.
    2. The DB bundled with the wheel at :data:`INTERNAL_ISIN_DB_PATH`.

    If the env var is set but unusable (points at a directory, or a location
    that cannot be seeded) a warning is logged and the bundled DB is returned.
    """
    env_isin_path = os.getenv("CASPARSER_ISIN_DB")
    if env_isin_path:
        candidate = pathlib.Path(env_isin_path)
        if candidate.is_file():
            return candidate
        if not candidate.exists() and _seed_db(candidate):
            return candidate
        if candidate.exists() and not candidate.is_file():
            logger.warning(
                "CASPARSER_ISIN_DB is set to %r but the path is not a regular file; "
                "falling back to bundled database at %s",
                env_isin_path,
                INTERNAL_ISIN_DB_PATH,
            )
    return INTERNAL_ISIN_DB_PATH


def dict_factory(cursor, row):
    return {col[0]: row[idx] for idx, col in enumerate(cursor.description)}


class DB:
    """Base class for database queries."""

    def __init__(self):
        self.connection: sqlite3.Connection | None = None
        self.cursor: sqlite3.Cursor | None = None

    def __enter__(self):
        self.initialize()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    def initialize(self):
        """Initialize database."""
        self.connection = sqlite3.connect(get_isin_db_path())
        self.connection.row_factory = dict_factory
        self.cursor = self.connection.cursor()

    def close(self):
        """Close database connection."""
        if self.cursor is not None:
            self.cursor.close()
            self.cursor = None
        if self.connection is not None:
            self.connection.close()
            self.connection = None

    def run_query(self, sql, arguments, fetchone=False):
        self_initialized = False
        if self.connection is None:
            self.initialize()
            self_initialized = True
        try:
            self.cursor.execute(sql, arguments)
            if fetchone:
                return self.cursor.fetchone()
            return self.cursor.fetchall()
        finally:
            if self_initialized:
                self.close()
