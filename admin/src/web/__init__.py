from flask import Flask
from flask import render_template
from .handlers.error import not_found, unauthorized, forbidden, internal_server_error, bad_request
from .config import config
from core import database
from web.controllers.request_controller import request_api_bp

# env es para definir si el entorno es de desarrollo, testing o producción
# static_folder es para definir la carpeta de archivos estáticos
def create_app(env="development", static_folder="../../static"):
    app = Flask(__name__, static_folder=static_folder)

    app.config.from_object(config[env])
    print(f"Configuración cargada: {env}")

    # Más adelante podemos sacar el print de la configuración
    engines = app.config.get('SQLALCHEMY_ENGINES') or {}
    if not engines.get('default'):
        raise RuntimeError(
            f"Falta la URL de la base de datos para el entorno '{env}'. "
            "En producción definí la variable de entorno DATABASE_URL."
        )

    # Cada vez que se levanta el servidor se crean las tablas que falten
    database.init_app(app)
    with app.app_context():
        database.create_tables()

    @app.route('/')
    def home():
        return render_template('home.html')

    app.register_error_handler(400, bad_request)
    app.register_error_handler(401, unauthorized)
    app.register_error_handler(403, forbidden)
    app.register_error_handler(404, not_found)
    app.register_error_handler(500, internal_server_error)


    app.register_blueprint(request_api_bp)


    @app.cli.command('reset-db')
    def reset_db():
        database.reset_db()
        print('Base de datos reiniciada.')

    


    @app.cli.command('seed-db')
    def seed_db():
        from core.database import db
        from core.models import Role, Sector, MealType, MenuType, PersonnelType, User, SystemSetting
        import bcrypt

        print("Cargando datos semilla...")

        # 0. Configuración del Sistema (Requerida por el Singleton)
        setting = SystemSetting(id=1, items_per_page=25, is_maintenance=False)
        db.session.add(setting)

        # 1. Roles
        r_admin = Role(name="Administrador")
        r_jefe = Role(name="Jefe de Servicio")
        r_alim = Role(name="Servicio de Alimentación")
        r_comedor = Role(name="Sector Comedor")
        db.session.add_all([r_admin, r_jefe, r_alim, r_comedor])
        
        # 2. Sectores
        s_quirofano = Sector(name="Quirofano", description="Sector de cirugías")
        s_guardia = Sector(name="Laboratorio De Guardia", description="Laboratorio")
        db.session.add_all([s_quirofano, s_guardia])

        # 3. Catálogos
        db.session.add_all([
            MealType(type="desayuno"), MealType(type="almuerzo"), 
            MealType(type="merienda"), MealType(type="cena")
        ])
        db.session.add_all([
            MenuType(name="General"), MenuType(name="Vegetariano"), MenuType(name="Celiaco")
        ])
        db.session.add_all([
            PersonnelType(name="Personal Fijo"), PersonnelType(name="Residente")
        ])

        db.session.commit()

        # 4. Usuario de prueba (Jefe de Servicio)
        hashed_pw = bcrypt.hashpw("123456".encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        test_jefe = User(
            first_name="Juan",
            last_name="Perez",
            email="jefe@hospital.com",
            dni="12345678",
            password_hash=hashed_pw,
            role_id=r_jefe.id,
            sector_id=s_quirofano.id
        )
        db.session.add(test_jefe)
        db.session.commit()

        print("¡Datos cargados con éxito!")

    return app


