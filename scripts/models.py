"""Modelo de parede sintética, sem relação com um aeroporto real."""

from pathlib import Path

from ifcopenshell import api
from ifctester import ids

folder = Path(__file__).resolve().parents[1] / "examples"
model = api.run("project.create_file", version="IFC4")
project = api.run(
    "root.create_entity", model, ifc_class="IfcProject", name="Modelo de teste"
)
api.run("unit.assign_unit", model)
ctx = api.run("context.add_context", model, context_type="Model")
body = api.run(
    "context.add_context",
    model,
    context_type="Model",
    context_identifier="Body",
    target_view="MODEL_VIEW",
    parent=ctx,
)
wall = api.run(
    "root.create_entity", model, ifc_class="IfcWall", name="Parede sintética"
)
representation = api.run(
    "geometry.add_wall_representation",
    model,
    context=body,
    length=5,
    height=3,
    thickness=0.25,
)
api.run(
    "geometry.assign_representation", model, product=wall, representation=representation
)
model.write(str(folder / "parede.ifc"))
spec = ids.Ids(title="Teste de nomenclatura")
rule = ids.Specification(name="Paredes identificadas", ifcVersion=["IFC4"])
rule.applicability.append(ids.Entity(name="IFCWALL"))
rule.requirements.append(ids.Attribute(name="Name"))
spec.specifications.append(rule)
spec.to_xml(str(folder / "parede.ids"))
