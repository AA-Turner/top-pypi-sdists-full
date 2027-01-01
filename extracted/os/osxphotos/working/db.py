import os
import re
import sqlite3


def get_photos_db_album_keyword_schema(db_path: str | os.PathLike) -> dict[str, str]:
    """Get the schema of the Photos database required to query albums and keywords.

    Args:
        db_path: Path to the Photos database.

    Returns: A dictionary containing schema info for the Photos database.

    Raises:
        ValueError: If the database schema does not match the expected schema.
    """

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    result = {}

    # Find the correct KEYWORD_JOIN
    # The table has always been Z_1KEYWORDS, but the column name can vary (e.g. Z_48KEYWORDS)
    # Assume the table might change in the future
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'Z_%KEYWORDS'"
    )
    try:
        keyword_table = cursor.fetchone()[0]
    except IndexError:
        raise ValueError(
            "Could not find the KEYWORDS table. Please check the database."
        )
    cursor.execute(f"PRAGMA table_info({keyword_table})")
    columns = cursor.fetchall()
    # find column name that that matches Z_\d+KEYWORDS
    # catch error if no column matches
    try:
        keyword_join = next(
            col[1] for col in columns if re.match(r"Z_\d+KEYWORDS", col[1])
        )
    except StopIteration:
        raise ValueError(
            "Could not find the KEYWORDS column. Please check the database."
        )
    result["KEYWORD_JOIN"] = f"{keyword_table}.{keyword_join}"

    # Find the correct ASSET_ALBUM_TABLE
    # This will be something like Z_28ASSETS
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'Z_%ASSETS'"
    )
    # filter out only tables matching Z_\d+ASSETS
    try:
        asset_album_table = next(
            table[0]
            for table in cursor.fetchall()
            if re.match(r"Z_\d+ASSETS", table[0])
        )
    except StopIteration:
        raise ValueError("Could not find the ASSETS table. Please check the database.")
    result["ASSET_ALBUM_TABLE"] = asset_album_table

    # Find the correct ALBUM_JOIN and ALBUM_SORT_ORDER
    # These match Z_\d+ALBUMS and Z_FOK_\d+ASSETS
    cursor.execute(f"PRAGMA table_info({asset_album_table})")
    columns = cursor.fetchall()
    try:
        album_join = next(col[1] for col in columns if re.match(r"Z_\d+ALBUMS", col[1]))
    except StopIteration:
        raise ValueError("Could not find the ALBUMS column. Please check the database.")
    try:
        album_sort_order = next(
            col[1] for col in columns if re.match(r"Z_FOK_\d+ASSETS", col[1])
        )
    except StopIteration:
        raise ValueError(
            "Could not find the ALBUMS_SORT_ORDER column. Please check the database."
        )
    result["ALBUM_JOIN"] = f"{asset_album_table}.{album_join}"
    result["ALBUM_SORT_ORDER"] = f"{asset_album_table}.{album_sort_order}"

    # Find the correct ASSET_ALBUM_JOIN
    # This will be something like Z_28ASSETS.Z_28ALBUMS
    try:
        asset_album_join = next(
            col[1] for col in columns if re.match(r"Z_\d+ALBUMS", col[1])
        )
    except StopIteration:
        raise ValueError(
            "Could not find the ASSET_ALBUM_JOIN column. Please check the database."
        )
    result["ASSET_ALBUM_JOIN"] = f"{asset_album_table}.{asset_album_join}"

    conn.close()
    return result


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("Usage: python db.py path_to_your_database.sqlite")
        sys.exit(1)
    db_structure = get_photos_db_album_keyword_schema(sys.argv[1])
    print(db_structure)
