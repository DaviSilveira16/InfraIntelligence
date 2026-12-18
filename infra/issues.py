"""Exporta apontamentos de revisão para BCF 2.1."""

from pathlib import Path
from tempfile import TemporaryDirectory

from .intake import Invalid


def bcf(entry):
    from bcf.v2.bcfxml import BcfXml

    if entry["kind"] != "ifc" or not entry["findings"]:
        raise Invalid("Registre primeiro uma revisão em um elemento IFC.")
    package = BcfXml.create_new(project_name=entry["title"])
    for f in entry["findings"]:
        item = entry["result"]["rows"][f["item"] - 1]
        package.add_topic(
            f"{item['Nome']} • {f['decision']}",
            f"IFC GUID {item['GUID']}\n{f['reason']}\nSHA-256 {entry['sha256']}",
            f["author"],
            "Issue",
            "Open",
        )
    with TemporaryDirectory() as tmp:
        file = Path(tmp) / "issues.bcfzip"
        package.save(file)
        return file.read_bytes()
