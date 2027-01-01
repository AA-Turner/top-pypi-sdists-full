import pathlib

filepath = pathlib.Path(
    "/private/var/folders/sb/8031jv2x2qs3pj3prpk225g40000gn/T/tmpshpuhj2n/wedding.jpg"
)
export_dir = "/var/folders/sb/8031jv2x2qs3pj3prpk225g40000gn/T/tmpshpuhj2n"

relative = str(pathlib.Path(filepath).relative_to(self.export_dir))
print(f"{relative=}")
