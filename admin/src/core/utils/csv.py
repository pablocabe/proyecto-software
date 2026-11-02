"""Utilidades genéricas para lectura y exportación de archivos CSV."""

import csv
import io
from typing import Any, Iterable

# Cabeceras del CSV de importación de personal (enunciado / ejemplo).
PERSONNEL_CSV_COLUMNS = (
    "dni",
    "first_name",
    "last_name",
    "personnel_type",
    "sector",
    "menu_type",
)


def parse_csv(stream: Any) -> tuple[list[str], list[tuple[int, dict[str, str]]]]:
    """Lee un CSV separado por comas en UTF-8, con o sin BOM.

    Devuelve (cabeceras, filas). Cada fila es (número de fila, datos) con valores
    recortados. La fila 1 es la cabecera. Archivo vacío → ([], []).
    Si el archivo no es UTF-8, lanza UnicodeDecodeError.
    """
    raw_data = stream.read()
    text = raw_data.decode("utf-8-sig") if isinstance(raw_data, bytes) else str(raw_data)
    if not text.strip():
        return [], []

    reader = csv.DictReader(io.StringIO(text))
    headers = [
        ((h or "").strip().lower()) for h in (reader.fieldnames or []) if h is not None
    ]
    rows = [
        (
            row_number,
            {
                (key or "").strip().lower(): (value or "").strip()
                for key, value in row.items()
                if key is not None
            },
        )
        for row_number, row in enumerate(reader, start=2)
    ]
    return headers, rows


def read_csv(stream: Any) -> list[tuple[int, dict[str, str]]]:
    """Lee un CSV y devuelve solo las filas de datos (compatibilidad)."""
    _headers, rows = parse_csv(stream)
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
