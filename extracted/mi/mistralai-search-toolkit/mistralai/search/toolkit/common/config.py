from os.path import abspath, dirname, join

from dynaconf import Dynaconf  # type: ignore[import-untyped]

current_dir = dirname(abspath(__file__))
# Go up one directory level to reach toolkit/ from toolkit/common/
toolkit_dir = dirname(current_dir)

settings = Dynaconf(
    settings_files=[
        join(toolkit_dir, "llm", "prompts", f)
        for f in [
            "ingestion.toml",
            "query_rewriting.toml",
            "reranker.toml",
            "query_extension.toml",
        ]
    ],
    load_dotenv=False,
)
