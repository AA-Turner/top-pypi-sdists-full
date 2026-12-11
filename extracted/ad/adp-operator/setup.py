# /opt/DataFlow/setup.py
from pathlib import Path

from setuptools import find_packages, setup


ROOT = Path(__file__).parent


setup(
    name="adp_operator",
    version="1.3.35",
    description="ADP operator management and C2C runtime tools",
    long_description=(ROOT / "README.md").read_text(encoding="utf-8"),
    long_description_content_type="text/markdown",
    packages=find_packages(include=(
        "adp_operator",
        "adp_operator.*",
    ), exclude=("adp_operator.certs", "adp_operator.certs.*")),
    package_data={
        "adp_operator.operators": [
            "dataflow_system_prompt_cache.bin",
            "*.frontend.zip",
        ],
    },
    python_requires=">=3.9",
    install_requires=[
        "docker",
        "fastapi",
        "pandas",
        "pyarrow",
        "pyarmor",
        "psutil",
        "python-dotenv",
        "python-multipart",
        "requests",
        "tqdm",
        "uvicorn",
        "colorlog",
        "cryptography",
        "watchdog",
        "websockets",
        "clickhouse_driver"
    ],
    entry_points={
        "console_scripts": [
            "adp=adp_operator.management.main:main",
        ],
    },
)

