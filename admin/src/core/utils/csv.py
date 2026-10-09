"""Utilidades genéricas para lectura y exportación de archivos CSV."""

import csv
import io
from typing import Any, Iterable


def read_csv(stream: Any) -> list[tuple[int, dict[str, str]]]:
    """Lee un stream o archivo CSV genérico.

    Detecta automáticamente codificación (utf-8, utf-8-sig, latin-1) y
    delimitador (coma, punto y coma, tab). Normaliza las cabeceras a minúsculas
    con guiones bajos.

    Retorna una lista de tuplas: (número_de_fila, diccionario_con_datos).
    """
    raw_data = stream.read()
    if isinstance(raw_data, bytes):
        try:
            text = raw_data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw_data.decode("latin-1")
    else:
        text = str(raw_data)

    if not text.strip():
        return []

    sample = text[:2048] if len(text) > 2048 else text
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        delimiter = dialect.delimiter
    except Exception:
        delimiter = ","

    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    if reader.fieldnames:
        reader.fieldnames = [
            header.strip().lower().replace(" ", "_")
            for header in reader.fieldnames
            if header
        ]

    rows: list[tuple[int, dict[str, str]]] = []
    for row_number, row in enumerate(reader, start=2):
        cleaned_row = {
            k: (v.strip() if isinstance(v, str) else v)
            for k, v in row.items()
            if k is not None
        }
        rows.append((row_number, cleaned_row))

    return rows


def generate_csv_bytes(
    fieldnames: list[str],
    rows: Iterable[dict[str, Any]],
) -> bytes:
    """Genera bytes de un CSV a partir de filas de datos y cabeceras.

    Incluye UTF-8 BOM para que Microsoft Excel abra caracteres especiales (ñ, tildes)
    sin desconfigurar codificación.
    """
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        writer.writerow(row)

    return output.getvalue().encode("utf-8-sig")

