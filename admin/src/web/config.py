import os

class Config:
    # Si no existe la variable de entorno SECRET_KEY se utiliza por defecto 'mysecretkey'
    SECRET_KEY = os.environ.get('SECRET_KEY', 'mysecretkey')
    TESTING = False
    SESSION_TYPE = 'filesystem'

# Las siguientes clases heredan de Config
class DevelopmentConfig(Config):
    TESTING = False
    DB_USER = os.environ.get('DB_USER', 'admin')
    DB_PASSWORD = os.environ.get('DB_PASSWORD', 'admin')
    DB_HOST = os.environ.get('DB_HOST', 'localhost')
    DB_PORT = os.environ.get('DB_PORT', '5432')
    DB_NAME = os.environ.get('DB_NAME', 'ludovica')
    # DB_URI = 'postgresql+psycopg://postgres:postgres@localhost:5432/mydatabase'
    SQLALCHEMY_ENGINES = {
        # Se podría poner de forma plana pero es mejor usar variables de entorno para evitar hardcodear las credenciales
        'default': f'postgresql+psycopg://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    }

class ProductionConfig(Config):
    SQLALCHEMY_ENGINES = {
        'default': os.environ.get('DATABASE_URL')
    }

class TestingConfig(Config):
    TESTING = True


# Diccionario de configuraciones
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}
