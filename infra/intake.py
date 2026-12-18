"""Entrada tabular sem executar expressões de planilhas."""

import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path
from unicodedata import normalize
from zipfile import ZipFile

from .domains.airport import WINDOW

FIELDS = ("id", "chegada_s", "atendimento_s")
MAX_SIZE = 2_000_000
MAX_ROWS = 10000


class Invalid(ValueError):
    def __init__(self, message, issues=None):
        super().__init__(message)
        self.issues = issues or []


def unique_keys(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise Invalid("Campo JSON duplicado. Use cada chave uma vez.")
    return obj


def worksheet(raw):
    from openpyxl import load_workbook

    with ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist()
        if (
            len(names) > 100
            or sum(x.file_size for x in archive.infolist()) > 8_000_000
            or any(
                n.lower().endswith(".bin") or "externallinks" in n.lower()
                for n in names
            )
        ):
            raise Invalid("Remova macros, vínculos externos ou excesso de conteúdo.")
    book = load_workbook(
        io.BytesIO(raw), read_only=True, data_only=False, keep_links=False
    )
    try:
        if len(book.worksheets) != 1:
            raise Invalid("Use uma única planilha.")
        sheet = book.worksheets[0]
        sheet.reset_dimensions()
        for row in sheet.iter_rows(max_row=MAX_ROWS + 2):
            if any(c.data_type == "f" for c in row):
                raise Invalid("Substitua as fórmulas por valores.")
            yield [c.value for c in row]
    finally:
        book.close()


def table(name, raw, fields=FIELDS):
    ext = Path(name).suffix.lower()
    if ext == ".json":
        items = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
        if type(items) is not list or not all(
            type(i) is dict and set(i) == set(fields) for i in items
        ):
            raise Invalid("Use uma lista de objetos com id, chegada_s e atendimento_s.")
        for item in items:
            yield [item[k] for k in fields]
        return
    if ext == ".csv":
        lines = io.StringIO(raw.decode("utf-8-sig"), newline="")
        rows = csv.reader(lines, strict=True)
    elif ext == ".xlsx":
        rows = worksheet(raw)
    else:
        raise Invalid("Use um arquivo CSV, XLSX ou JSON.")
    header = next(rows, [])
    if len(header) != 3 or set(header) != set(fields):
        raise Invalid(
            "Confira as colunas e unidades. Use id,chegada_s,atendimento_s em segundos."
        )
    indices = [header.index(f) for f in fields]
    for row in rows:
        yield [row[i] for i in indices] if len(row) == 3 else []


def suggest_columns(raw, ext):
    if not 0 < len(raw) <= MAX_SIZE:
        raise Invalid("O arquivo deve ter entre 1 byte e 2 MB.")
    if ext == ".json":
        items = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_keys)
        columns = (
            list(items[0])
            if isinstance(items, list) and items and isinstance(items[0], dict)
            else []
        )
    elif ext == ".xlsx":
        rows = worksheet(raw)
        try:
            columns = next(rows, [])
        finally:
            rows.close()
    elif ext == ".csv":
        columns = next(
            csv.reader(io.StringIO(raw.decode("utf-8-sig")), strict=True), []
        )
    else:
        raise Invalid("Use CSV, XLSX ou JSON.")
    if (
        len(columns) != 3
        or any(type(c) is not str or not 1 <= len(c.strip()) <= 80 for c in columns)
        or len(set(columns)) != 3
    ):
        raise Invalid("Use exatamente três cabeçalhos distintos e preenchidos.")
    aliases = (
        {"id", "passageiro", "passenger_id", "identificador"},
        {"chegada", "arrival", "arrival_time"},
        {"atendimento", "duracao", "service", "service_time"},
    )
    evidence = {}
    for column in columns:
        token = re.sub(
            r"[\W]+",
            "_",
            normalize("NFKD", column).encode("ascii", "ignore").decode().casefold(),
        ).strip("_")
        base, _, suffix = token.rpartition("_")
        evidence[column] = (base, suffix) if suffix in {"min", "s"} else (token, None)
    fields = []
    for names in aliases:
        candidates = [c for c, (base, _) in evidence.items() if base in names]
        fields.append(candidates[0] if len(candidates) == 1 else "")
    units = {evidence[c][1] for c in fields[1:] if c}
    unit = units.pop() if len(units) == 1 and all(fields[1:]) else None
    return {"columns": columns, "fields": fields, "unit": unit}


def timestamp(value):
    if type(value) is not str or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", value
    ):
        raise Invalid("Use data e hora ISO 8601 com segundos e fuso explícito.")
    try:
        return datetime.fromisoformat(value)
    except ValueError as exc:
        raise Invalid("Data, horário ou fuso inválido.") from exc


def parse(name, raw, mapping=None):
    if not 0 < len(raw) <= MAX_SIZE:
        raise Invalid("O arquivo deve ter entre 1 byte e 2 MB.")
    seen, data, issues = set(), [], []
    last = -1
    try:
        fields = FIELDS
        multiplier = 1
        start = None
        if mapping is not None:
            fields = mapping["fields"]
            if (
                not isinstance(fields, list)
                or len(fields) != 3
                or len(set(fields)) != 3
                or not all(type(x) is str and 1 <= len(x) <= 80 for x in fields)
                or mapping["unit"] not in ("s", "min")
            ):
                raise Invalid("Confira os nomes das colunas e a unidade de tempo.")
            multiplier = 60 if mapping["unit"] == "min" else 1
            mode = mapping.get("arrival", "relative")
            if mode == "iso8601":
                start = timestamp(mapping.get("start"))
                if (start.hour, start.minute, start.second) != (6, 0, 0):
                    raise Invalid(
                        "Declare as 06:00:00 no fuso inicial da janela de quatro horas."
                    )
            elif mode != "relative":
                raise Invalid("Formato de chegada desconhecido.")
        for number, row in enumerate(table(name, raw, fields), 1):
            if number > MAX_ROWS:
                raise Invalid("Divida a base em até 10.000 passageiros por estudo.")
            error = ""
            if len(row) != 3 or any(v in (None, "") for v in row):
                error = "Preencha os três campos."
            elif type(row[0]) not in (int, str) or not re.fullmatch(
                r"[\w-]{1,48}", str(row[0])
            ):
                error = "Use ID alfanumérico de até 48 caracteres."
            elif str(row[0]) in seen:
                error = "ID duplicado. Identifique cada passageiro uma só vez."
            elif not re.fullmatch("[0-9]{1,5}", str(row[2])):
                error = "Informe a duração inteira na unidade declarada."
            else:
                d = int(row[2]) * multiplier
                t = None
                if start is None:
                    if re.fullmatch("[0-9]{1,5}", str(row[1])):
                        t = int(row[1]) * multiplier
                    else:
                        error = "Informe a chegada inteira na unidade declarada."
                else:
                    try:
                        t = int((timestamp(row[1]) - start).total_seconds())
                    except Invalid as exc:
                        error = str(exc)
                if t is not None:
                    if not 0 <= t < WINDOW or not 1 <= d <= 3600:
                        error = (
                            "Use chegada de 0 a 14399 s e atendimento de 1 a 3600 s."
                        )
                    elif t < last:
                        error = "Ordene as chegadas por tempo crescente."
                    else:
                        seen.add(str(row[0]))
                        data.append((str(row[0]), t, d))
                        last = t
            if error:
                issues.append(f"Registro {number} · {error}")
    except Invalid:
        raise
    except Exception as exc:
        raise Invalid(
            "Arquivo ilegível. Confira formato, separador e codificação UTF-8."
        ) from exc
    if issues:
        raise Invalid(
            f"{len(issues)} registro(s) com erros. Primeiros 30 abaixo.", issues[:30]
        )
    if not data:
        raise Invalid("Inclua ao menos um passageiro.")
    warnings = []
    if len(data) < 20:
        warnings.append("Amostra pequena. O P95 coincide com o máximo.")
    if len({t for _, t, _ in data}) != len(data):
        warnings.append("Chegadas simultâneas seguem a ordem do arquivo.")
    if start is not None:
        warnings.append(
            "Chegadas em ISO 8601 foram convertidas para segundos decorridos no fuso de referência."
        )
    return data, warnings
