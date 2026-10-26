"""Horarios por defecto de cada comida y del corte de pedidos.

El enunciado no fija los valores.
El Administrador los cambia desde la aplicación privada.

Los id coinciden con el seed de meal_types (1 Desayuno … 4 Cena).
"""

from datetime import time
from typing import NamedTuple


class MealWindowDefault(NamedTuple):
    """Clave de columna, id de meal_types, nombre y rango inicial."""

    key: str
    meal_type_id: int
    name: str
    start: time
    end: time


MEAL_WINDOW_DEFAULTS: tuple[MealWindowDefault, ...] = (
    MealWindowDefault("breakfast", 1, "Desayuno", time(6, 0), time(9, 0)),
    MealWindowDefault("lunch", 2, "Almuerzo", time(11, 0), time(14, 0)),
    MealWindowDefault("snack", 3, "Merienda", time(15, 0), time(17, 0)),
    MealWindowDefault("dinner", 4, "Cena", time(19, 0), time(22, 0)),
)

# Ejemplo del enunciado: con corte a las 18:00, el jueves se carga hasta el miércoles a las 18:00.
DEFAULT_ORDER_CUTOFF = time(18, 0)
