import csv
import io
import json
from zipfile import ZipFile

from bs4 import BeautifulSoup
from openpyxl import load_workbook

from .models import Record


def unique_object(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("Duplicate JSON field")
    return row


def mapped_record(row, defaults, mapping):
    if len(set(mapping.values())) != len(mapping):
        raise ValueError("Ambiguous column mapping")
    fields = {dest: row[key] for key, dest in mapping.items()} if mapping else row
    values = {**defaults, **{k: v for k, v in fields.items() if v not in ("", None)}}
    # A mapping is a projection, never authorization to relax source constraints.
    permissions = []
    for group in (defaults, row, fields):
        for key, value in group.items():
            if key.strip().casefold() == "rights":
                if value not in ("internal", "redistributable"):
                    raise ValueError("Invalid source rights")
                permissions.append(value)
    if permissions:
        values["rights"] = (
            "internal" if "internal" in permissions else "redistributable"
        )
    if "synthetic" in row:
        original = Record.model_validate({**values, "synthetic": row["synthetic"]})
        if (
            "synthetic" in values
            and Record.model_validate(values).synthetic != original.synthetic
        ):
            raise ValueError("Dataset flag conflict")
        return original
    return Record.model_validate(values)


def sheet(data):
    with ZipFile(data) as archive:
        if sum(x.file_size for x in archive.infolist()) > 20_000_000:
            raise ValueError("Large workbook")
    book = load_workbook(data, read_only=True, keep_links=False)
    try:
        if len(book.worksheets) != 1:
            raise ValueError("Use one sheet")
        ws = book.active
        ws.reset_dimensions()
        for row in ws:
            if len(row) > 64 or any(c.data_type == "f" for c in row):
                raise ValueError("Invalid sheet or formula")
            yield [c.value for c in row]
    finally:
        book.close()


def table(rows):
    header = next(rows, [])
    if not header or len(set(header)) != len(header):
        raise ValueError("Invalid headers")
    for row in rows:
        yield dict(zip(header, row, strict=True))


def read(path, defaults, mapping):
    if not path.is_file() or path.stat().st_size > 5_000_000:
        raise ValueError("Invalid file size")
    ext = path.suffix.lower()
    if ext == ".xlsx":
        rows = table(sheet(io.BytesIO(path.read_bytes())))
    else:
        text = path.read_text(encoding="utf-8-sig")
        if ext == ".csv":
            rows = table(csv.reader(io.StringIO(text), strict=True))
        elif ext == ".json":
            rows = json.loads(text, object_pairs_hook=unique_object)
            if isinstance(rows, dict):
                rows = [rows]
            if not isinstance(rows, list):
                raise ValueError("Expected records")
        elif ext in {".txt", ".md", ".html", ".htm"}:
            if ext in {".html", ".htm"}:
                doc = BeautifulSoup(text, "html.parser")
                for tag in doc(["script", "style", "template"]):
                    tag.decompose()
                text = doc.get_text(" ", strip=True)
            rows = [{"text": text}]
        else:
            raise ValueError("Unsupported extension")
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or i > 50000:
            raise ValueError("Invalid row")
        yield mapped_record(row, defaults, mapping)
