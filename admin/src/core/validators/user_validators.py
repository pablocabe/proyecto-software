import re

from pydantic import BaseModel, Field, ValidationInfo, field_validator
from pydantic_core import PydanticCustomError

# Formato mínimo: texto, una @, y un dominio con al menos un punto. Sin espacios.
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Letras, incluidas tildes y ñ. Un espacio, un guion o un apóstrofe solo entre palabras.
_NAME_PATTERN = re.compile(r"^[^\W\d_]+(?:[ '\-][^\W\d_]+)*$")

# Cada vez que un field_validator no implementa mode="before", automáticamente es mode="after".

class UserFormDTO(BaseModel):
    """Campos que el alta y la edición validan de forma idéntica por lo que heredan de esta clase.

    Solo valida la forma del envío (capa 1), sin consultas a la base.
    El controlador no arma esta clase: usa UserCreateDTO o UserUpdateDTO, que la heredan.
    El controlador elige el mensaje de error al atrapar ValidationError, usando el type de cada error.
    El texto del segundo argumento de PydanticCustomError es una descripción interna, en inglés.
    Unicidad, rol y sector se resuelven en UserService.
    """

    first_name: str = Field(min_length=1, max_length=50)
    last_name: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=1, max_length=100)
    dni: str
    role_id: int = Field(gt=0)  # gt = 0 significa id > 0
    # None cuando el rol no es Jefe de Servicio. El select puede llegar vacío.
    sector_id: int | None = Field(default=None, gt=0)

    @field_validator("first_name", "last_name", mode="before")
    @classmethod
    def strip_name(cls, value: object) -> object:
        """Saca espacios de más antes de medir el largo y revisar las letras."""
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @field_validator("first_name", "last_name")
    @classmethod
    def name_characters(cls, value: str) -> str:
        """Acepta letras, espacios, guion y apóstrofe. Rechaza números y símbolos."""
        if not _NAME_PATTERN.match(value):
            raise PydanticCustomError("name_format", "Name contains invalid characters")
        return value

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: object) -> object:
        """Recorta el email y lo pasa a minúsculas antes de revisar el formato.

        Admin@Hospital.com y admin@hospital.com quedan iguales.
        """
        if isinstance(value, str):
            return value.strip().lower()
        return value

    @field_validator("email")
    @classmethod
    def email_format(cls, value: str) -> str:
        """Rechaza un email que no tiene el formato mínimo."""
        if not _EMAIL_PATTERN.match(value):
            raise PydanticCustomError("email_format", "Invalid email format")
        return value

    @field_validator("dni", mode="before")
    @classmethod
    def strip_dni(cls, value: object) -> object:
        """Saca espacios de los costados. El DNI sigue siendo texto."""
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("dni")
    @classmethod
    def dni_digits(cls, value: str) -> str:
        """Exige 7 u 8 dígitos, sin puntos.

        Se deja como texto: pasarlo a int borraría un cero a la izquierda.
        """
        if not value.isdigit() or not 7 <= len(value) <= 8:
            raise PydanticCustomError("dni_digits", "DNI must have 7 or 8 digits")
        return value

    @field_validator("sector_id", mode="before")
    @classmethod
    def empty_sector_is_none(cls, value: object) -> object:
        """Un select vacío llega como "". Para este campo, vacío es None."""
        if isinstance(value, str) and not value.strip():
            return None
        return value


class UserCreateDTO(UserFormDTO):
    """Datos de alta de un usuario, como llegan del formulario o del JSON.

    La contraseña es obligatoria y tiene que coincidir con la confirmación.
    """

    password: str = Field(min_length=8)
    confirm_password: str = Field(min_length=8)

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, value: str, info: ValidationInfo) -> str:
        """Compara las dos contraseñas cuando la primera ya pasó su largo mínimo.

        El error queda en confirm_password, que es el campo que la persona
        puede corregir. confirm_password no es una columna.
        """
        password = info.data.get("password")
        if password is not None and value != password:
            raise PydanticCustomError("passwords_mismatch", "Passwords do not match")
        return value


class UserUpdateDTO(UserFormDTO):
    """Datos de edición de un usuario, como llegan del formulario o del JSON.

    La contraseña viaja vacía cuando no se cambia: queda en None y el
    servicio conserva el hash actual. Si viene una clave nueva, tiene que
    cumplir el largo mínimo y coincidir con la confirmación.

    is_active es el Sí/No del formulario. Si el rol es Jefe de Servicio, la
    obligación del sector se chequea en UserService, igual que el email repetido.
    """

    password: str | None = Field(default=None, min_length=8)
    confirm_password: str | None = Field(default=None, min_length=8)
    is_active: bool

    @field_validator("password", "confirm_password", mode="before")
    @classmethod
    def empty_password_is_none(cls, value: object) -> object:
        """Un campo vacío significa que la contraseña actual se conserva.

        No se recorta: un espacio puede ser parte de la clave nueva.
        """
        if isinstance(value, str) and value == "":
            return None
        return value

    @field_validator("is_active", mode="before")
    @classmethod
    def parse_is_active(cls, value: object) -> object:
        """Acepta el Sí/No del select, que llega como texto."""
        if not isinstance(value, str):
            return value
        normalized = value.strip().lower()
        # Ver más adelante si se puede simplificar este diccionario por solo true y false.
        if normalized in {"1", "true", "si", "sí", "yes", "on"}:
            return True
        if normalized in {"0", "false", "no", "off"}:
            return False
        return value

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, value: str | None, info: ValidationInfo) -> str | None:
        """Exige que las dos claves coincidan cuando se escribió una nueva.

        Si la primera no pasó el largo mínimo, no está en info.data y esta
        regla no se suma. Si las dos llegaron vacías, las dos quedan en None.
        """
        if "password" not in info.data:
            return value
        if info.data["password"] != value:
            raise PydanticCustomError("passwords_mismatch", "Passwords do not match")
        return value
