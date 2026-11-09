"""DTO de alta y edición de cupos."""

from typing import Any
from pydantic import BaseModel, Field, model_validator

# Tope de personas regulares por sector + tipo de comida (evita amounts absurdos).
QUOTA_AMOUNT_MAX = 999


class QuotaFormDTO(BaseModel):
    """Datos de alta o edición de un cupo, como llegan del formulario o del JSON.

    El alta y la edición piden los mismos campos: sector, tipo de comida y
    cantidad. Las fechas las completa la base. El tipo de menú no entra: el
    cupo no depende de él.
    """

    sector_id: int = Field(gt=0)
    meal_type_id: int = Field(gt=0)
    amount: int = Field(gt=0, le=QUOTA_AMOUNT_MAX)

    @model_validator(mode="before")
    @classmethod
    def check_amount(cls, data: Any) -> Any:
        """Acepta `quantity` o `cantidad` como alias de `amount`."""
        if isinstance(data, dict):
            if "amount" not in data and "quantity" in data:
                data["amount"] = data["quantity"]
            elif "amount" not in data and "cantidad" in data:
                data["amount"] = data["cantidad"]
        return data
