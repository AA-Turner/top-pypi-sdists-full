import re
from collections.abc import Iterable
from itertools import islice

DEFAULT_KEYWORD_SEARCH_LINES = 15


def run_keyword_detection(
    *,
    lines: Iterable[Iterable[str]],
    keyword: str,
    num_search_lines: int = DEFAULT_KEYWORD_SEARCH_LINES,
    filename: str | None = None,
    skip_filename_in_detection: bool = False,
) -> bool:
    try:
        file_body = "".join(
            cell for line in islice(lines, num_search_lines) for cell in line
        )
        if not skip_filename_in_detection and filename is not None:
            file_body = filename + file_body
        return (
            str(file_body).lower().find(keyword.lower()) != -1
            or re.search(keyword, file_body, flags=re.IGNORECASE) is not None
        )
    except re.error:
        return False
    except UnicodeError:
        return False
