"""Utilidades para hashing y verificación de contraseñas."""

import bcrypt

def hash_password(password: str) -> str:
    """
    Genera un hash seguro a partir de una contraseña en texto plano.
    """
    # Genera el 'salt' (semilla) automáticamente
    salt = bcrypt.gensalt()
    # Hashea la contraseña codificada en bytes
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    # Devuelve el string decodificado para guardarlo en la base de datos PostgreSQL
    return hashed.decode('utf-8')

def check_password(password: str, hashed_password: str) -> bool:
    """
    Verifica si una contraseña ingresada en texto plano coincide con el hash almacenado.
    """
    return bcrypt.checkpw(
        password.encode('utf-8'), 
        hashed_password.encode('utf-8')
    )