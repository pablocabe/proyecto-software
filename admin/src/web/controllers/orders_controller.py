import traceback
from datetime import datetime
from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from pydantic import ValidationError
from sqlalchemy import and_

from core.database import db
from core.models.order import Order
from core.models.request_detail import RequestDetail
from core.services.order_service import OrderService, OrderValidationError
from core.validators.order_validator import OrderCreateDTO
from core.services.personnel_service import PersonnelService
from core.services.sector_service import SectorService
from core.services.user_service import UserService
from core.services.role_service import RoleService
from core.services.personnel_type_service import PersonnelTypeService
from core.services.request_detail_service import RequestDetailService
from core.repositories.order_repository import OrderRepository
from core.repositories.request_detail_repository import RequestDetailRepository
from core.constants.roles import ROLE_JEFE_DE_SERVICIO
from core.constants.personnel_types import PERSONNEL_TYPE_RESIDENTE
from ..helpers.auth import permission_required, current_user_id

orders_bp = Blueprint("orders", __name__, url_prefix="/orders")


@orders_bp.route("/")
@permission_required("order_index")
def index():
    """
    Listado principal de pedidos:
    - Si el usuario es Jefe de Servicio, restringe la vista a los pedidos de su sector.
    - Si es otro rol (Admin, Servicio de Alimentación), lista los pedidos de todos los sectores.
    - Calcula de forma atómica el estado ('Confirmado', 'En Revisión', 'Autorizado', etc.) y total de viandas de cada pedido.
    """
    user = UserService.find_by_id(current_user_id())
    role = RoleService.get(user.role_id) if user else None
    
    # Restricción de ámbito por rol
    if role and role.name == ROLE_JEFE_DE_SERVICIO:
        sector_id = user.sector_id
    else:
        sector_id = None
    
    orders = OrderService.list_orders(sector_id=sector_id)
    
    # Cálculo atómico de estados consolidados
    orders_with_status = []
    for order in orders:
        orders_with_status.append({
            "order": order,
            "status": OrderService.get_order_status(order),
            "total_requests": len(order.requests)
        })
        
    return render_template("orders/index.html", orders_with_status=orders_with_status)


@orders_bp.route("/api/availability")
@permission_required("order_new")
def check_availability():
    """
    API endpoint para consultar qué personas ya tienen comidas reservadas en un rango de fechas.
    Retorna un JSON con la lista de tuplas {personnel_id, meal_type_id} ocupadas para deshabilitarlas en la interfaz.
    """
    start_date_str = request.args.get("start_date")
    end_date_str = request.args.get("end_date")

    if not start_date_str or not end_date_str:
        return jsonify({"taken": []})

    try:
        start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
        end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"taken": []}), 400

    taken_records = db.session.query(
        RequestDetail.personnel_id,
        RequestDetail.meal_type_id
    ).filter(
        RequestDetail.meal_date >= start_date,
        RequestDetail.meal_date <= end_date
    ).distinct().all()

    taken = [{"personnel_id": r[0], "meal_type_id": r[1]} for r in taken_records]
    return jsonify({"taken": taken})


@orders_bp.route("/new", methods=["GET", "POST"])
@permission_required("order_new")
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
    
    # 1. Traer personal fijo y asignado activo del sector
    personnel_list, _ = PersonnelService.list(sector_id=sector_id, is_active=True, per_page=1000)
    
    # 2. Traer residentes activos sin sector asignado (disponibles para cualquier jefe de servicio)
    residente_type = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_RESIDENTE)
    residents_list = []
    if residente_type:
        all_residents, _ = PersonnelService.list(personnel_type_id=residente_type.id, is_active=True, per_page=1000)
        residents_list = [r for r in all_residents if r.sector_id is None]
        
    # Mezclar y desduplicar (personal del sector + residentes sin sector)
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
        traceback.print_exc()
        flash(f"Ocurrió un error inesperado al generar el pedido: {str(e)}", "error")
        
    return render_template("orders/new.html", sector=sector, personnel=final_personnel_list)


@orders_bp.route("/<int:order_id>/delete", methods=["POST"])
@permission_required("order_destroy")
def delete(order_id: int):
    """
    Eliminación atómica del pedido:
    - Valida que el pedido pertenezca al sector del jefe de servicio.
    - Valida que se encuentre en estado 'Confirmado' (sin autorizaciones previas).
    - Elimina en cascada las solicitudes hijas y el registro padre.
    """
    user = UserService.find_by_id(current_user_id())
    sector_id = user.sector_id

    try:
        OrderService.delete_order(order_id, sector_id)
        flash("Pedido eliminado exitosamente.", "success")
    except ValueError as e:
        flash(str(e), "error")
    except Exception as e:
        flash(f"Error inesperado al eliminar el pedido: {str(e)}", "error")

    return redirect(url_for("orders.index"))


@orders_bp.route("/<int:order_id>/edit", methods=["GET", "POST"])
@permission_required("order_update")
def edit(order_id: int):
    """
    Agregado de viandas a un pedido existente:
    - Valida que el pedido esté en estado 'Confirmado'.
    - Detecta de forma atómica qué personas aún tienen comidas disponibles en el período.
    - Inserta las nuevas viandas dentro de la misma transacción.
    """
    order = OrderService.get_by_id(order_id)
    if not order:
        flash("Pedido no encontrado.", "error")
        return redirect(url_for("orders.index"))

    user = UserService.find_by_id(current_user_id())
    sector_id = user.sector_id
    if order.sector_id != sector_id:
        flash("No tiene permisos para modificar un pedido de otro sector.", "error")
        return redirect(url_for("orders.index"))

    # Validar que el pedido esté en estado Confirmado
    if OrderService.get_order_status(order) != "Confirmado":
        flash("Solo se pueden agregar personas a pedidos en estado 'Confirmado'.", "error")
        return redirect(url_for("orders.index"))

    # Determinar start_date y end_date actuales del pedido
    if not order.requests:
        flash("El pedido no tiene solicitudes, créelo nuevamente.", "error")
        return redirect(url_for("orders.index"))

    start_date = min(r.meal_date for r in order.requests)
    end_date = max(r.meal_date for r in order.requests)
    
    # 1. Traer personal fijo y asignado activo del sector
    personnel_list, _ = PersonnelService.list(sector_id=sector_id, is_active=True, per_page=1000)
    
    # 2. Traer residentes activos sin sector asignado (disponibles para cualquier jefe de servicio)
    residente_type = PersonnelTypeService.get_by_name(PERSONNEL_TYPE_RESIDENTE)
    residents_list = []
    if residente_type:
        all_residents, _ = PersonnelService.list(personnel_type_id=residente_type.id, is_active=True, per_page=1000)
        residents_list = [r for r in all_residents if r.sector_id is None]
        
    all_personnel_map = {p.id: p for p in personnel_list}
    for r in residents_list:
        all_personnel_map[r.id] = r
        
    # Consultar viandas ya asignadas en el período para todo el personal del sector y residentes
    taken_meals_list = []
    if all_personnel_map:
        taken_meals_db = db.session.query(
            RequestDetail.personnel_id, RequestDetail.meal_type_id
        ).filter(
            RequestDetail.personnel_id.in_(list(all_personnel_map.keys())),
            RequestDetail.meal_date >= start_date,
            RequestDetail.meal_date <= end_date
        ).distinct().all()
        taken_meals_list = [(p, m) for p, m in taken_meals_db]

    taken_meals_set = set(taken_meals_list)

    # Filtrar personal: mostrar aquellos que pueden registrar nuevas viandas (tienen al menos 1 comida disponible de las 4)
    final_personnel_list = []
    for p in all_personnel_map.values():
        occupied_meals_count = sum(1 for m_id in (1, 2, 3, 4) if (p.id, m_id) in taken_meals_set)
        if occupied_meals_count < 4:
            final_personnel_list.append(p)

    # Ordenar por apellido
    final_personnel_list.sort(key=lambda p: p.last_name)
    
    if request.method == "GET":
        return render_template("orders/edit.html", order=order, start_date=start_date, end_date=end_date, personnel=final_personnel_list, taken_meals=taken_meals_list)
        
    # POST handling
    meal_data = {}
    for key, value in request.form.items():
        if key.startswith("meal_") and value:
            parts = key.split("_")
            if len(parts) >= 4:
                meal_type_id = parts[1]
                person_id = int(value)
                if meal_type_id not in meal_data:
                    meal_data[meal_type_id] = []
                meal_data[meal_type_id].append(person_id)
                
    if not any(meal_data.values()):
        flash("Debe seleccionar al menos una comida para un personal.", "error")
        return render_template("orders/edit.html", order=order, start_date=start_date, end_date=end_date, personnel=final_personnel_list, taken_meals=taken_meals_list)

    try:
        # Guardar todo en una transacción atómica
        RequestDetailService.create_batch_requests(
            order_id=order.id,
            sector_id=sector_id,
            start_date=start_date,
            end_date=end_date,
            meal_data=meal_data
        )
        OrderRepository.commit()
        
        flash("Personal agregado al pedido exitosamente.", "success")
        return redirect(url_for("orders.index"))
        
    except ValueError as e:
        flash(f"Error: {str(e)}", "error")
    except Exception as e:
        traceback.print_exc()
        OrderRepository.rollback()
        flash(f"Ocurrió un error inesperado al agregar las solicitudes: {str(e)}", "error")
        
    return render_template("orders/edit.html", order=order, start_date=start_date, end_date=end_date, personnel=final_personnel_list, taken_meals=taken_meals_list)


@orders_bp.route("/<int:order_id>/request/<int:request_id>/delete", methods=["POST"])
@permission_required("order_update")
def delete_request(order_id: int, request_id: int):
    """
    Elimina una vianda puntual de un pedido:
    - Valida pertenencia al sector del usuario y estado 'Confirmado'.
    - Elimina la solicitud de la base de datos de manera atómica.
    """
    order = OrderService.get_by_id(order_id)
    if not order:
        flash("Pedido no encontrado.", "error")
        return redirect(url_for("orders.index"))

    user = UserService.find_by_id(current_user_id())
    if order.sector_id != user.sector_id:
        flash("No tiene permisos para modificar este pedido.", "error")
        return redirect(url_for("orders.index"))

    if OrderService.get_order_status(order) != "Confirmado":
        flash("Solo se pueden quitar viandas de pedidos en estado 'Confirmado'.", "error")
        return redirect(url_for("orders.index"))

    req = db.session.get(RequestDetail, request_id)
    if not req or req.order_id != order_id:
        flash("La vianda especificada no existe en este pedido.", "error")
        return redirect(url_for("orders.index"))

    try:
        db.session.delete(req)
        db.session.commit()
        flash("Vianda eliminada exitosamente del pedido.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Ocurrió un error al intentar eliminar la vianda: {str(e)}", "error")

    if request.form.get("from_remove_bulk"):
        return redirect(url_for("orders.remove_bulk", order_id=order_id))

    return redirect(url_for("orders.index"))


@orders_bp.route("/<int:order_id>/remove", methods=["GET", "POST"], endpoint="remove")
@orders_bp.route("/<int:order_id>/remove_bulk", methods=["GET", "POST"], endpoint="remove_bulk")
@permission_required("order_update")
def remove(order_id: int):
    """
    Eliminación masiva o selectiva de viandas de un pedido:
    - GET: Renderiza formulario mostrando el personal del pedido y las comidas asignadas.
    - POST: Elimina de forma atómica todas las viandas coincidentes con el personal, comidas y rango de fechas seleccionados.
    """
    order = OrderService.get_by_id(order_id)
    if not order:
        flash("Pedido no encontrado.", "error")
        return redirect(url_for("orders.index"))

    user = UserService.find_by_id(current_user_id())
    if order.sector_id != user.sector_id:
        flash("No tiene permisos para modificar este pedido.", "error")
        return redirect(url_for("orders.index"))

    if OrderService.get_order_status(order) != "Confirmado":
        flash("Solo se pueden quitar viandas de pedidos en estado 'Confirmado'.", "error")
        return redirect(url_for("orders.index"))

    if not order.requests:
        flash("El pedido no tiene solicitudes para eliminar.", "error")
        return redirect(url_for("orders.index"))

    min_date = min(r.meal_date for r in order.requests)
    max_date = max(r.meal_date for r in order.requests)
    
    # Obtener el personal YA incluido en este pedido
    included_personnel_map = {r.personnel.id: r.personnel for r in order.requests}
    personnel_list = list(included_personnel_map.values())
    personnel_list.sort(key=lambda p: p.last_name)
    
    # Identificar qué comidas tiene cada persona en este pedido
    person_meals = {}
    for req in order.requests:
        pid = req.personnel_id
        mid = req.meal_type_id
        if pid not in person_meals:
            person_meals[pid] = set()
        person_meals[pid].add(mid)

    if request.method == "GET":
        return render_template(
            "orders/remove_bulk.html",
            order=order,
            min_date=min_date,
            max_date=max_date,
            personnel=personnel_list,
            person_meals=person_meals
        )
        
    # Procesamiento del POST
    start_date_str = request.form.get("start_date")
    end_date_str = request.form.get("end_date")
    
    if not start_date_str or not end_date_str:
        flash("Las fechas son obligatorias.", "error")
        return redirect(url_for("orders.remove", order_id=order.id))
        
    start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    end_date = datetime.strptime(end_date_str, "%Y-%m-%d").date()
    
    meal_data = {}
    for key, value in request.form.items():
        if key.startswith("meal_") and value:
            parts = key.split("_")
            if len(parts) >= 4:
                meal_type_id = int(parts[1])
                person_id = int(value)
                if meal_type_id not in meal_data:
                    meal_data[meal_type_id] = []
                meal_data[meal_type_id].append(person_id)
                
    if not any(meal_data.values()):
        flash("Debe seleccionar al menos una vianda para eliminar.", "error")
        return redirect(url_for("orders.remove", order_id=order.id))

    try:
        deleted_count = 0
        for meal_type_id, person_ids in meal_data.items():
            for p_id in person_ids:
                # Filtrar las viandas que coinciden dentro del rango de fechas
                reqs_to_delete = db.session.query(RequestDetail).filter(
                    RequestDetail.order_id == order_id,
                    RequestDetail.personnel_id == p_id,
                    RequestDetail.meal_type_id == meal_type_id,
                    RequestDetail.meal_date >= start_date,
                    RequestDetail.meal_date <= end_date
                ).all()
                
                for r in reqs_to_delete:
                    db.session.delete(r)
                    deleted_count += 1
                    
        db.session.commit()
        
        if deleted_count > 0:
            flash(f"Se eliminaron {deleted_count} viandas exitosamente.", "success")
        else:
            flash("No se encontraron viandas para eliminar con los criterios seleccionados.", "info")
            
        return redirect(url_for("orders.index"))
        
    except Exception as e:
        db.session.rollback()
        traceback.print_exc()
        flash(f"Ocurrió un error inesperado al eliminar las solicitudes: {str(e)}", "error")
        
    return redirect(url_for("orders.remove_bulk", order_id=order.id))


@orders_bp.route("/<int:order_id>/personnel/<int:personnel_id>/meal/<int:meal_type_id>/delete", methods=["POST"])
@permission_required("order_update")
def delete_personnel_meal(order_id: int, personnel_id: int, meal_type_id: int):
    """
    Elimina todas las viandas de un tipo de comida específico (ej. todos los Almuerzos)
    para un integrante determinado dentro del pedido.
    """
    order = OrderService.get_by_id(order_id)
    if not order:
        flash("Pedido no encontrado.", "error")
        return redirect(url_for("orders.index"))

    user = UserService.find_by_id(current_user_id())
    if order.sector_id != user.sector_id:
        flash("No tiene permisos para modificar este pedido.", "error")
        return redirect(url_for("orders.index"))

    if OrderService.get_order_status(order) != "Confirmado":
        flash("Solo se pueden quitar viandas de pedidos en estado 'Confirmado'.", "error")
        return redirect(url_for("orders.index"))

    reqs = db.session.query(RequestDetail).filter(
        RequestDetail.order_id == order_id,
        RequestDetail.personnel_id == personnel_id,
        RequestDetail.meal_type_id == meal_type_id
    ).all()

    if not reqs:
        flash("No se encontraron viandas de ese tipo para el integrante seleccionado.", "info")
        return redirect(url_for("orders.remove_bulk", order_id=order_id))

    person_name = f"{reqs[0].personnel.last_name}, {reqs[0].personnel.first_name}"
    meal_name = reqs[0].meal_type.type
    count = len(reqs)

    for r in reqs:
        db.session.delete(r)

    db.session.commit()
    flash(f"Se eliminaron las viandas de {meal_name} ({count}) de {person_name}.", "success")
    return redirect(url_for("orders.remove_bulk", order_id=order_id))


@orders_bp.route("/<int:order_id>/personnel/<int:personnel_id>/delete", methods=["POST"])
@permission_required("order_update")
def delete_personnel_from_order(order_id: int, personnel_id: int):
    """
    Elimina la totalidad de viandas asignadas a una persona dentro de un pedido en una sola operación.
    """
    order = OrderService.get_by_id(order_id)
    if not order:
        flash("Pedido no encontrado.", "error")
        return redirect(url_for("orders.index"))

    user = UserService.find_by_id(current_user_id())
    if order.sector_id != user.sector_id:
        flash("No tiene permisos para modificar este pedido.", "error")
        return redirect(url_for("orders.index"))

    if OrderService.get_order_status(order) != "Confirmado":
        flash("Solo se pueden quitar viandas de pedidos en estado 'Confirmado'.", "error")
        return redirect(url_for("orders.index"))

    reqs = db.session.query(RequestDetail).filter(
        RequestDetail.order_id == order_id,
        RequestDetail.personnel_id == personnel_id
    ).all()

    if not reqs:
        flash("No se encontraron viandas para este integrante en el pedido.", "info")
        return redirect(url_for("orders.remove_bulk", order_id=order_id))

    person_name = f"{reqs[0].personnel.last_name}, {reqs[0].personnel.first_name}"
    count = len(reqs)

    for r in reqs:
        db.session.delete(r)

    db.session.commit()
    flash(f"Se quitaron todas las viandas ({count}) de {person_name} del pedido.", "success")
    return redirect(url_for("orders.remove_bulk", order_id=order_id))

