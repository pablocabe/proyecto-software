import os

class Config:
    # Si no existe la variable de entorno SECRET_KEY se utiliza por defecto 'mysecretkey'
    SECRET_KEY = os.environ.get('SECRET_KEY', 'mysecretkey')
    TESTING = False
    SESSION_TYPE = 'filesystem'

# Las siguientes clases heredan de Config
class DevelopmentConfig(Config):
    TESTING = True

class ProductionConfig(Config):
    pass

class TestingConfig(Config):
    TESTING = True


# Diccionario de configuraciones
config = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig
}
