"""Utilidades para hashing y verificación de contraseñas."""

import bcrypt

# bcrypt solo usa los primeros 72 bytes; más largo es inválido o se trunca según la lib.
BCRYPT_MAX_PASSWORD_BYTES = 72


def password_utf8_byte_length(password: str) -> int:
    """Largo en bytes UTF-8 de la contraseña en texto plano."""
    return len(password.encode("utf-8"))


def fits_bcrypt_password(password: str) -> bool:
    """True si la contraseña no supera el tope de bcrypt (72 bytes)."""
    return password_utf8_byte_length(password) <= BCRYPT_MAX_PASSWORD_BYTES


def hash_password(password: str) -> str:
    """
    Genera un hash seguro a partir de una contraseña en texto plano.
    """
    # Genera el 'salt' (semilla) automáticamente
    salt = bcrypt.gensalt()
    # Hashea la contraseña codificada en bytes
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    # Devuelve el string decodificado para guardarlo en la base de datos PostgreSQL
    return hashed.decode("utf-8")


def check_password(password: str, hashed_password: str) -> bool:
    """
    Verifica si una contraseña ingresada en texto plano coincide con el hash almacenado.
    """
    return bcrypt.checkpw(
        password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )
