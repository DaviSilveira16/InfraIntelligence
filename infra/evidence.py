"""Extração local, com origem e revisão humana por trecho."""

import io
import re
from math import dist, floor, sqrt

from .core import integer
from .intake import Invalid
from .lab import number


def document(raw, ext):
    if ext == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(raw))
        if reader.is_encrypted or len(reader.pages) > 100:
            raise Invalid("Use PDF sem senha de até 100 páginas.")
        pages = [p.extract_text() for p in reader.pages]
    elif ext in (".md", ".txt"):
        pages = raw.decode("utf-8-sig").split("\f")
    else:
        raise Invalid("Envie texto, Markdown ou PDF.")
    if sum(map(len, pages)) > 300000 or not any(t.strip() for t in pages):
        raise Invalid(
            "Use até 300 mil caracteres de texto legível. PDF digitalizado requer OCR."
        )
    rows = []
    for page, text in enumerate(pages, 1):
        for line, original in enumerate(text.splitlines(), 1):
            if not original.strip():
                continue
            match = re.search(
                r"\b(deve[m]?|deverá|obrigatóri[oa]|requisito|mínimo|máximo|limite)\b",
                original,
                re.IGNORECASE,
            )
            parameters = re.findall(
                r"\b\d+(?:[.,]\d+)?\s*(?:min|mm|m²|km|m|s|h|%|L/s)(?!\w)", original
            )
            rows.append(
                {
                    "Página": page,
                    "Linha": line,
                    "Trecho": original,
                    "Classificação": "Requisito candidato" if match else "Contexto",
                    "Parâmetros": ", ".join(parameters),
                    "Confiança": "Indício lexical"
                    if match
                    else "Evidência insuficiente",
                }
            )
            if len(rows) > 3000:
                raise Invalid("Divida o documento em partes de até 3.000 linhas.")
    return {
        "rows": rows,
        "message": "Busca local por termos. Confira cada trecho na fonte antes de aceitar uma evidência.",
    }


def geo(raw):
    import json

    from pyproj import Geod, Transformer
    from shapely.geometry import shape
    from shapely.geometry.polygon import orient
    from shapely.validation import explain_validity

    obj = json.loads(raw)
    if (
        obj["type"] != "FeatureCollection"
        or "crs" in obj
        or not 1 <= len(obj["features"]) <= 500
    ):
        raise Invalid(
            "Use FeatureCollection em longitude/latitude WGS84 com até 500 elementos."
        )
    result = []
    geometries = []
    identifiers = set()
    ellipsoid = Geod(ellps="WGS84")
    transforms = {}
    for i, feature in enumerate(obj["features"]):
        geometry = shape(feature["geometry"])
        if (
            geometry.geom_type not in ("Point", "LineString", "Polygon")
            or geometry.is_empty
            or not geometry.is_valid
        ):
            raise Invalid(
                f"Geometria #{i + 1} incompatível • {explain_validity(geometry)}"
            )
        west, south, east, north = geometry.bounds
        if not (-180 <= west <= east <= 180 and -90 <= south <= north <= 90):
            raise Invalid("Coordenadas fora da faixa WGS84.")
        if east - west >= 180 or north - south >= 90:
            raise Invalid(
                "Divida geometrias extensas ou próximas ao antimeridiano em recortes locais."
            )
        x, y = geometry.centroid.coords[0][:2]
        east_m = north_m = epsg = None
        if -80 <= y <= 84:
            epsg = (32600 if y >= 0 else 32700) + min(60, int((x + 180) // 6) + 1)
            if epsg not in transforms:
                transforms[epsg] = Transformer.from_crs(4326, epsg, always_xy=True)
            east_m, north_m = transforms[epsg].transform(x, y, errcheck=True)
            east_m, north_m = round(east_m, 3), round(north_m, 3)
        area = None
        length = None
        if geometry.geom_type == "Polygon":
            area, length = ellipsoid.geometry_area_perimeter(orient(geometry, sign=1))
            area = round(abs(area), 3)
        elif geometry.geom_type == "LineString":
            length = ellipsoid.geometry_length(geometry)
        name = str((feature.get("properties") or {}).get("name", i + 1))[:100]
        identifier = feature.get("id")
        if identifier is not None:
            if (
                type(identifier) not in (str, int)
                or not 1 <= len(str(identifier).strip()) <= 100
            ):
                raise Invalid(
                    "Use IDs GeoJSON inteiros ou textuais de até 100 caracteres."
                )
            identifier = str(identifier)
            if identifier in identifiers:
                raise Invalid("IDs de feições duplicados.")
            identifiers.add(identifier)
        result.append(
            {
                "Elemento": name,
                "ID": identifier,
                "Tipo": geometry.geom_type,
                "Longitude": geometry.centroid.x,
                "Latitude": geometry.centroid.y,
                "EPSG UTM": epsg,
                "E (m)": east_m,
                "N (m)": north_m,
                "Extensão ou perímetro externo (m)": round(length, 3)
                if length is not None
                else None,
                "Área (m²)": area,
                "Interseções anteriores": ", ".join(
                    str(j + 1)
                    for j, g in enumerate(geometries)
                    if g.intersects(geometry)
                ),
            }
        )
        geometries.append(geometry)
    return {
        "rows": result,
        "features": [f["geometry"] for f in obj["features"]],
        "message": "WGS84 em graus. Centroide plano convertido para UTM por elemento entre 80° S e 84° N. Compare E e N apenas no mesmo EPSG. Medidas geodésicas sem altitude. Interseções 2D incluem contato nas bordas.",
    }


def envelope(vertices):
    return [(min(vertices[i::3]), max(vertices[i::3])) for i in range(3)]


def overlaps(first, second):
    return all(min(b, d) - max(a, c) > 0.001 for (a, b), (c, d) in zip(first, second))


def simplify_mesh(vertices, faces, tolerance):
    """Agrupe vértices por célula mantendo um vértice original por grupo."""
    cell = tolerance / sqrt(3)
    mapped = []
    ids = {}
    reduced = []
    deviation = 0
    for i in range(0, len(vertices), 3):
        point = vertices[i : i + 3]
        key = tuple(floor(v / cell) for v in point)
        if key not in ids:
            ids[key] = len(reduced)
            reduced.append(point)
        j = ids[key]
        mapped.append(j)
        deviation = max(deviation, dist(point, reduced[j]))
    indices = []
    for i in range(0, len(faces), 3):
        triangle = [mapped[j] for j in faces[i : i + 3]]
        if len(set(triangle)) == 3:
            indices.extend(triangle)
    # Descarte vértices que ficaram sem face na representação.
    remap = {key: i for i, key in enumerate(sorted(set(indices)))}
    return (
        [v for key in remap for v in reduced[key]],
        [remap[index] for index in indices],
        deviation,
    )


def building(raw, ids_raw=None, options=None):
    import ifcopenshell as ifc
    from ifcopenshell import geom
    from ifcopenshell.util import element

    model = ifc.file.from_string(raw.decode("utf-8-sig"))
    objects = model.by_type("IfcElement")
    if not 1 <= len(objects) <= 500:
        raise Invalid("Use um recorte com 1 a 500 elementos IFC.")
    settings = geom.settings()
    settings.set("use-world-coords", True)
    rows, meshes = [], []
    boxes = []
    options = options or {}
    budget = integer(options.get("meshValues", 120000), 120000)
    maximum = budget
    tolerance = number(options.get("simplifyMm", 0), 0, 100) / 1000
    if tolerance and tolerance < 0.0001:
        raise Invalid("Use tolerância zero ou pelo menos 0,1 mm.")
    simplified = 0
    for obj in objects:
        props = element.get_psets(obj)
        container = element.get_container(obj)
        row = {
            "Nome": obj.Name or "—",
            "GUID": obj.GlobalId,
            "Tipo": obj.is_a(),
            "Contêiner": container.Name if container else "—",
            "Propriedades": str(props)[:2000],
            "Malha": "Ausente",
            "Possíveis conflitos com itens anteriores": "Sem análise",
        }
        if tolerance:
            row["Deslocamento máximo de vértice (mm)"] = None
        if budget > 0 and obj.Representation:
            try:
                item = geom.create_shape(settings, obj)
                verts = list(item.geometry.verts)
                faces = list(item.geometry.faces)
                if not verts or not faces:
                    row["Malha"] = "Sem faces"
                else:
                    box = envelope(verts)
                    row["Possíveis conflitos com itens anteriores"] = (
                        ", ".join(
                            str(number)
                            for number, prior in boxes
                            if overlaps(box, prior)
                        )
                        or "Nenhum"
                    )
                    boxes.append((len(rows) + 1, box))
                    if tolerance:
                        small_v, small_f, error = simplify_mesh(verts, faces, tolerance)
                        if (
                            small_f
                            and error <= tolerance
                            and len(small_v) + len(small_f) < len(verts) + len(faces)
                        ):
                            verts, faces = small_v, small_f
                            row["Deslocamento máximo de vértice (mm)"] = round(
                                error * 1000, 4
                            )
                    size = len(verts) + len(faces)
                    if size <= budget:
                        meshes.append(
                            {"vertices": verts, "indices": faces, "name": obj.GlobalId}
                        )
                        budget -= size
                        simple = (
                            row.get("Deslocamento máximo de vértice (mm)") is not None
                        )
                        row["Malha"] = "Simplificada" if simple else "Disponível"
                        simplified += int(simple)
                    else:
                        row["Malha"] = "Excede limite"
            except RuntimeError:
                row["Malha"] = "Erro de geometria"
        elif obj.Representation:
            row["Malha"] = "Excede limite"
        rows.append(row)
    checks = []
    if ids_raw:
        from defusedxml import ElementTree
        from ifctester import ids

        ElementTree.fromstring(ids_raw)
        spec = ids.from_string(ids_raw.decode("utf-8-sig"))
        spec.validate(model)
        for rule in spec.specifications:
            checks.append(
                {
                    "Especificação": rule.name,
                    "Aplicáveis": len(rule.applicable_entities),
                    "Falhas": len(rule.failed_entities),
                    "Resultado do teste": str(rule.status),
                }
            )
    return {
        "rows": rows,
        "meshes": meshes,
        "checks": checks,
        "message": f"{model.schema} • {len(objects)} elementos e {len(meshes)} malhas. {maximum - budget} de {maximum} valores geométricos."
        + (
            f" {simplified} malhas simplificadas. Deslocamento de vértice limitado a {tolerance * 1000:g} mm. Faces degeneradas podem desaparecer."
            if tolerance
            else ""
        )
        + " A triagem de interferência usa caixas do modelo original com sobreposição superior a 1 mm em cada eixo. Confira as geometrias.",
    }
