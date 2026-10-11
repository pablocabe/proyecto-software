from datetime import date
from math import ceil
from flask import Blueprint, flash, redirect, render_template, request, url_for

from core.services.authorization_service import (
    AuthorizationService,
    AuthorizationValidationError,
    AuthorizationNotFoundError,
    AuthorizationConflictError,
    AuthorizationForbiddenError,
)
from core.services.sector_service import SectorService
from core.services.system_setting_service import SystemSettingService
from core.validators.authorization_validator import AuthorizationItemDTO
from core.utils.dates import parse_optional_date, format_api_date
from core.constants.authorizations import (
    AUTHORIZATION_STATUS_AUTORIZADA,
    AUTHORIZATION_STATUS_RECHAZADA,
    ORDER_STATUS_CONFIRMADO,
    ORDER_STATUS_EN_REVISION,
    ORDER_STATUS_AUTORIZADO,
    ORDER_STATUS_RECHAZADO,
)
from ..helpers.auth import permission_required, current_user_id

authorizations_web_bp = Blueprint("authorizations", __name__, url_prefix="/authorizations")


@authorizations_web_bp.route("/")
@permission_required("authorization_index")
def index():
    """Listado de pedidos para revisión y autorización (Servicio de Alimentación)."""
    sector_id_str = request.args.get("sector_id", "").strip()
    status = request.args.get("status", "").strip()
    start_date_str = request.args.get("start_date", "").strip()
    end_date_str = request.args.get("end_date", "").strip()
    page_str = request.args.get("page", "1").strip()

    try:
        start_date = parse_optional_date(start_date_str)
        end_date = parse_optional_date(end_date_str)
        sector_id = int(sector_id_str) if sector_id_str else None
        page = max(1, int(page_str) if page_str.isdigit() else 1)
    except ValueError:
        flash("Parámetros de filtro o fechas inválidos.", "danger")
        start_date = None
        end_date = None
        sector_id = None
        page = 1

    per_page = SystemSettingService.get_items_per_page()

    orders_data, total_count = AuthorizationService.list_authorizations(
        start_date=start_date,
        end_date=end_date,
        sector_id=sector_id,
        status=status if status else None,
        page=page,
        per_page=per_page,
    )

    total_pages = max(1, ceil(total_count / per_page)) if total_count else 1
    sectors = SectorService.list_all()

    filters = {
        "sector_id": sector_id_str,
        "status": status,
        "start_date": start_date_str,
        "end_date": end_date_str,
    }

    return render_template(
        "authorizations/index.html",
        orders=orders_data,
        sectors=sectors,
        filters=filters,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
    )


@authorizations_web_bp.route("/<int:order_id>")
@permission_required("authorization_show")
def show(order_id: int):
    """Detalle completo del pedido para revisar y autorizar viandas."""
    try:
        detail = AuthorizationService.get_order_authorization_detail(order_id)
        return render_template("authorizations/show.html", order=detail)
    except AuthorizationNotFoundError as e:
        flash(str(e), "danger")
        return redirect(url_for("authorizations.index"))
    except Exception as e:
        flash(f"Error al cargar el pedido: {str(e)}", "danger")
        return redirect(url_for("authorizations.index"))


@authorizations_web_bp.route("/<int:order_id>/authorize", methods=["POST"])
@permission_required("authorization_update")
def authorize(order_id: int):
    """Procesa las autorizaciones nominadas para las viandas de un pedido."""
    user_id = current_user_id()
    if not user_id:
        flash("Debe iniciar sesión para operar.", "danger")
        return redirect(url_for("auth.login"))

    # Recoger las decisiones del formulario (por cada solicitud req_<id>)
    items_to_process: list[AuthorizationItemDTO] = []
    for key, value in request.form.items():
        if key.startswith("status_"):
            try:
                req_id = int(key.split("_")[1])
                st = value.strip().capitalize()
                if st in (AUTHORIZATION_STATUS_AUTORIZADA, AUTHORIZATION_STATUS_RECHAZADA):
                    items_to_process.append(AuthorizationItemDTO(request_detail_id=req_id, status=st))
            except (ValueError, IndexError):
                continue

    if not items_to_process:
        flash("No se seleccionó ninguna solicitud para autorizar o rechazar.", "warning")
        return redirect(url_for("authorizations.show", order_id=order_id))

    try:
        result = AuthorizationService.authorize_order(
            order_id=order_id,
            authorizer_id=user_id,
            items=items_to_process,
        )
        flash(f"Decisiones de autorización registradas exitosamente. Nuevo estado: {result['status']}.", "success")
    except (AuthorizationValidationError, AuthorizationConflictError, AuthorizationForbiddenError) as e:
        flash(str(e), "danger")
    except Exception as e:
        flash(f"Error inesperado al procesar autorizaciones: {str(e)}", "danger")

    return redirect(url_for("authorizations.show", order_id=order_id))


@authorizations_web_bp.route("/<int:order_id>/reject", methods=["POST"])
@permission_required("authorization_reject")
def reject(order_id: int):
    """Rechaza completamente el pedido."""
    user_id = current_user_id()
    if not user_id:
        flash("Debe iniciar sesión para operar.", "danger")
        return redirect(url_for("auth.login"))

    reason = request.form.get("reason", "").strip() or None

    try:
        result = AuthorizationService.reject_order(
            order_id=order_id,
            authorizer_id=user_id,
            reason=reason,
        )
        flash("El pedido ha sido rechazado completamente.", "info")
    except (AuthorizationConflictError, AuthorizationForbiddenError) as e:
        flash(str(e), "danger")
    except Exception as e:
        flash(f"Error inesperado al rechazar el pedido: {str(e)}", "danger")

    return redirect(url_for("authorizations.show", order_id=order_id))

