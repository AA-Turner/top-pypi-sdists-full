"""Build-time extraction of pinned Python sources for ModelAudit."""

from pathlib import Path
from zipfile import ZipFile


def extract_reference(wheel: Path, target: Path) -> None:
    """Keep source and redistribution notices only. Never import the wheel."""
    required = {"torch/__init__.py", "torch/_utils.py", "LICENSE", "NOTICE"}
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            if name.startswith("torch/") and name.endswith(".py"):
                relative = name
            elif name.endswith((".dist-info/licenses/LICENSE", ".dist-info/licenses/NOTICE")):
                relative = name.rsplit("/", 1)[1]
            else:
                continue
            dest = target / relative
            if not dest.resolve().is_relative_to(target.resolve()):
                raise ValueError("invalid source path")
            dest.parent.mkdir(parents=True, exist_ok=True)
            with dest.open("xb") as output:
                output.write(archive.read(name))
            required.discard(relative)
    if required:
        raise ValueError(f"missing reference files: {sorted(required)}")


if __name__ == "__main__":
    extract_reference(Path("/torch.whl"), Path("/reference"))
