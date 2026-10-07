from pydantic import BaseModel, Field


class QuotaFormDTO(BaseModel):
    """Datos de alta o edición de un cupo, como llegan del formulario o del JSON.

    El alta y la edición piden los mismos campos: sector, tipo de comida y
    cantidad. Las fechas las completa la base. El tipo de menú no entra: el
    cupo no depende de él.

    Acá no hay consultas. Que el sector exista y esté activo, y que no haya
    otro cupo para el mismo sector y el mismo tipo de comida, se resuelven
    más adelante en el servicio (las consultas van al repositorio).
    """

    sector_id: int = Field(gt=0)
    meal_type_id: int = Field(gt=0)
    amount: int = Field(gt=0)
