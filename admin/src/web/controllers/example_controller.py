from flask import Blueprint, request, render_template, redirect, url_for, flash
from core.services.example_services import ExampleUserService

# Definimos el Blueprint del controlador 
example_bp = Blueprint('example_user', __name__, url_prefix='/example-users')

@example_bp.route('/create', methods=['GET', 'POST'])
def create():
    """
    Capa de Controlador:
    Solo interpreta la petición HTTP (formularios), llama al Servicio y devuelve la Vista (HTML).
    No contiene lógica de base de datos ni reglas de negocio complejas.
    """
    if request.method == 'POST':
        try:
            # Leer los datos del formulario web
            user_data = request.form.to_dict()
            
            # Llamar al Servicio para que aplique la lógica y guarde
            ExampleUserService.create_user(user_data)
            
            # Respuesta HTTP exitosa
            flash("Usuario creado con éxito.", "success")
            return redirect(url_for('example_user.create'))
            
        except ValueError as e:
            # Si el servicio detecta un problema (DNI repetido), lanza un ValueError.
            # El controlador lo atrapa y se lo muestra al usuario en rojo.
            flash(str(e), "danger")
    
    # 5. Respuesta GET o renderizado de formulario tras un error
    return render_template('users/create.html') 