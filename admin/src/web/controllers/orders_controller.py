from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from pydantic import ValidationError

from core.services.order_service import OrderService, OrderValidationError
from core.validators.order_validator import OrderCreateDTO
from core.services.personnel_service import PersonnelService
from core.services.sector_service import SectorService
from core.services.personnel_type_service import PersonnelTypeService
from core.constants.personnel_types import PERSONNEL_TYPE_RESIDENTE
from ..helpers.auth import permission_required, current_user_id

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")

@orders_bp.route("/new", methods=["GET", "POST"])
@permission_required("sector_show")
def new():
    sector_id = request.args.get("sector_id")
    if not sector_id:
        flash("Debe seleccionar un sector para crear un pedido.", "error")
        return redirect(url_for("sectors.index"))
        
    sector_id = int(sector_id)
    sector = SectorService.find_by_id(sector_id)
    if not sector:
        flash("Sector inválido.", "error")
        return redirect(url_for("sectors.index"))
        
    user_id = current_user_id()
    
    # 1. Traer personal fijo activo del sector
    personnel_list, _ = PersonnelService.list(sector_id=sector_id, is_active=True, per_page=1000)
    
    # 2. Traer todos los residentes activos (pueden ser sumados a cualquier pedido)
    residente_type = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_RESIDENTE)
    residents_list = []
    if residente_type:
        residents_list, _ = PersonnelService.list(personnel_type_id=residente_type.id, is_active=True, per_page=1000)
        
    # Mezclar y desduplicar (por si algún residente tiene este sector asignado accidentalmente)
    all_personnel_map = {p.id: p for p in personnel_list}
    for r in residents_list:
        all_personnel_map[r.id] = r
        
    final_personnel_list = list(all_personnel_map.values())
    
    # Ordenar por apellido
    final_personnel_list.sort(key=lambda p: p.last_name)
    
    if request.method == "GET":
        return render_template("orders/new.html", sector=sector, personnel=final_personnel_list)
        
    # POST handling
    start_date_str = request.form.get("start_date")
    end_date_str = request.form.get("end_date")
    
    if not start_date_str or not end_date_str:
        flash("Las fechas son obligatorias.", "error")
        return render_template("orders/new.html", sector=sector, personnel=final_personnel_list)
    
    meal_data = {}
    for key, value in request.form.items():
        if key.startswith("meal_") and value:
            # key is "meal_<type>_person_<id>"
            parts = key.split("_")
            if len(parts) >= 4:
                meal_type_id = parts[1]
                person_id = int(value)
                if meal_type_id not in meal_data:
                    meal_data[meal_type_id] = []
                meal_data[meal_type_id].append(person_id)
                
    if not any(meal_data.values()):
        flash("Debe seleccionar al menos una comida para un personal.", "error")
        return render_template("orders/new.html", sector=sector, personnel=final_personnel_list)

    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
        
        dto = OrderCreateDTO(
            service_chief_id=user_id,
            sector_id=sector_id,
            load_date=datetime.now().date()
        )
        
        # Llamar al orquestador que hace flush a todo y luego commit
        OrderService.create_full_order(dto, start_date, end_date, meal_data)
        
        flash("Pedido y solicitudes de viandas creados exitosamente.", "success")
        return redirect(url_for("sectors.show", sector_id=sector_id))
        
    except ValueError as e:
        flash(f"Error: {str(e)}", "error")
    except OrderValidationError as e:
        err_msg = ", ".join(e.errors.values())
        flash(f"Error en los datos del pedido: {err_msg}", "error")
    except Exception as e:
        import traceback
        traceback.print_exc()
        flash(f"Ocurrió un error inesperado al generar el pedido: {str(e)}", "error")
        
    return render_template("orders/new.html", sector=sector, personnel=final_personnel_list)

