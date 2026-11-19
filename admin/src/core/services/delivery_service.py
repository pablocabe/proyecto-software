"""Servicio de dominio para la gestión de entregas físicas de comidas (Sector Comedor).

Reglas de negocio (Enunciado §9 y Sector Comedor):
- Cada persona incluida debe tener autorización vigente (estado 'Autorizada').
- No permite retirar dos veces la misma comida autorizada (HTTP 409).
- Fecha, hora y usuario responsable del comedor se completan automáticamente en el servidor.
- Permite registrar la entrega de una o varias comidas en la misma operación atómica.
"""

from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy.exc import IntegrityError

from core.exceptions.delivery import (
    DeliveryBadRequestError,
    DeliveryConflictError,
    DeliveryForbiddenError,
    DeliveryNotFoundError,
    DeliveryValidationError,
)
from core.models.delivery import Delivery
from core.models.request_detail import RequestDetail
from core.repositories.delivery_repository import DeliveryRepository
from core.services.authorization_service import AuthorizationService
from core.services.request_detail_service import RequestDetailService
from core.services.user_service import UserService
from core.constants.authorizations import AUTHORIZATION_STATUS_AUTORIZADA
from core.utils.dates import format_api_date, format_iso_datetime, today_ar


class DeliveryService:
    """Lógica de negocio para las entregas del Sector Comedor."""

    @staticmethod
    def user_has_deliveries(user_id: int) -> bool:
        """True si el usuario registró al menos una entrega."""
        return DeliveryRepository.exists_for_user(user_id)

    @staticmethod
    def _serialize_delivery(delivery: Delivery) -> dict[str, Any]:
        """Serializa una entrega con sus relaciones."""
        auth = delivery.authorization
        req = auth.request_detail if auth else None
        person = req.personnel if req else None
        meal_type = req.meal_type if req else None
        menu_type = req.menu_type if req else None
        order = req.order if req else None
        sector = order.sector if order else None
        user = delivery.user

        return {
            "id": delivery.id,
            "delivered_at": format_iso_datetime(delivery.delivered_at),
            "pickup_person": delivery.pickup_person,
            "delivered_by": {
                "id": user.id if user else delivery.user_id,
                "name": f"{user.first_name} {user.last_name}" if user else None,
                "email": user.email if user else None,
            },
            "meal": {
                "request_detail_id": req.id if req else None,
                "meal_date": format_api_date(req.meal_date) if req else None,
                "meal_type": meal_type.type if meal_type else None,
                "meal_type_id": req.meal_type_id if req else None,
                "menu_type": menu_type.name if menu_type else None,
                "menu_type_id": req.menu_type_id if req else None,
                "condition": req.condition if req else None,
                "personnel": (
                    {
                        "id": person.id if person else None,
                        "dni": person.dni if person else None,
                        "name": (f"{person.first_name} {person.last_name}" if person else None),
                        "first_name": person.first_name if person else None,
                        "last_name": person.last_name if person else None,
                    }
                    if person
                    else None
                ),
                "sector": (
                    {
                        "id": sector.id if sector else None,
                        "name": sector.name if sector else None,
                    }
                    if sector
                    else None
                ),
            },
            "authorization_id": delivery.authorization_id,
        }

    @staticmethod
    def _format_pickup_person(
        details_to_deliver: list[RequestDetail],
        pickup_person: str | None = None,
        pickup_person_id: int | None = None,
        pickup_dni: str | None = None,
    ) -> str:
        """Obtiene el texto del responsable del retiro a partir de las entidades cargadas de BD."""
        included_people = {
            req.personnel_id: req.personnel
            for req in details_to_deliver
            if req.personnel_id is not None
        }

        if pickup_person_id is not None:
            if pickup_person_id not in included_people:
                raise DeliveryValidationError(
                    {
                        "pickup_person_id": (
                            "El responsable seleccionado debe ser una de las personas incluidas en "
                            "el retiro."
                        )
                    }
                )
            person = included_people[pickup_person_id]
            if person is not None:
                return f"{person.first_name} {person.last_name} (DNI {person.dni})"[:100]
            return "Comensal registrado"

        if pickup_person:
            if pickup_dni:
                return f"{pickup_person} (DNI {pickup_dni})"[:100]
            return pickup_person[:100]

        if len(included_people) == 1:
            only_person = next(iter(included_people.values()))
            if only_person is not None:
                return f"{only_person.first_name} {only_person.last_name}"[:100]

        raise DeliveryValidationError(
            {
                "pickup_person": (
                    "El responsable del retiro es obligatorio cuando el retiro incluye más de una "
                    "persona."
                )
            }
        )

    @staticmethod
    def create_deliveries(
        *,
        user_id: int,
        pickup_person: str | None = None,
        pickup_person_id: int | None = None,
        pickup_dni: str | None = None,
        request_detail_ids: list[int] | None = None,
        person_ids: list[int] | None = None,
        meal_type_id: int | None = None,
        meal_date: date | None = None,
    ) -> list[dict[str, Any]]:
        """Registra la entrega física de una o más viandas en una sola operación atómica.

        Reglas:
        - Cada vianda debe estar en estado 'Autorizada'. Si alguna no lo está: HTTP 400.
        - Ninguna vianda puede estar ya entregada. Si alguna ya fue entregada: HTTP 409.
        - El tipo de menú entregado se toma siempre de la solicitud autorizada.
        - Si el retiro incluye una sola persona, esa persona es el responsable por defecto.
        - Si incluye más de una persona, el responsable es obligatorio (HTTP 400 si falta).
        """
        user = UserService.find_by_id(user_id)
        if not user or not user.is_active:
            raise DeliveryForbiddenError("El usuario operador no existe o se encuentra inactivo.")

        today = today_ar()
        target_date = meal_date or today
        if meal_date is not None and meal_date != today:
            raise DeliveryValidationError("Solo se pueden registrar entregas para la fecha actual.")

        # Determinar viandas (RequestDetails) a través de RequestDetailService
        details_to_deliver: list[RequestDetail] = []

        if request_detail_ids:
            for rid in request_detail_ids:
                req = RequestDetailService.get_by_id(rid)
                if not req:
                    raise DeliveryValidationError("La solicitud indicada no existe.")
                details_to_deliver.append(req)
        elif person_ids:
            if not meal_type_id:
                raise DeliveryValidationError(
                    "Debe indicar el tipo de comida ('meal_type_id') al especificar personas."
                )
            for pid in person_ids:
                req = RequestDetailService.find_by_person_date_meal(pid, target_date, meal_type_id)
                if not req:
                    raise DeliveryValidationError(
                        f"No se encontró solicitud para la persona en la fecha "
                        f"{format_api_date(target_date)} y comida seleccionada."
                    )
                details_to_deliver.append(req)
        else:
            raise DeliveryValidationError(
                "Debe proporcionar las solicitudes o personas a entregar."
            )

        clean_pickup = DeliveryService._format_pickup_person(
            details_to_deliver=details_to_deliver,
            pickup_person=pickup_person,
            pickup_person_id=pickup_person_id,
            pickup_dni=pickup_dni,
        )

        now_utc = datetime.now(timezone.utc)
        deliveries_to_create: list[Delivery] = []

        for req in details_to_deliver:
            auth = req.authorization
            person_name = (
                f"{req.personnel.first_name} {req.personnel.last_name}"
                if req.personnel
                else "Comensal"
            )

            # 1. Validar que la comida sea de la fecha actual
            if req.meal_date != today:
                raise DeliveryValidationError(
                    f"Solo se pueden entregar comidas autorizadas para la fecha actual (la vianda "
                    f"de '{person_name}' es del {format_api_date(req.meal_date)})."
                )

            # 2. Validar que tenga autorización y que esté 'Autorizada' (enunciado: HTTP 400)
            if not auth or auth.status != AUTHORIZATION_STATUS_AUTORIZADA:
                raise DeliveryBadRequestError(
                    f"La vianda de '{person_name}' no cuenta con "
                    "autorización vigente para esta fecha."
                )

            # 3. Validar que no haya sido entregada previamente (409 Conflict)
            existing_delivery = DeliveryRepository.get_by_authorization_id(auth.id)
            if existing_delivery is not None or auth.delivery is not None:
                raise DeliveryConflictError(
                    f"La comida autorizada para '{person_name}' ya fue " "entregada previamente.",
                    fields={"request_detail_id": [req.id]},
                )

            delivery = Delivery(
                authorization_id=auth.id,
                user_id=user.id,
                delivered_at=now_utc,
                pickup_person=clean_pickup,
            )
            deliveries_to_create.append(delivery)

        try:
            DeliveryRepository.save_all_with_flush(deliveries_to_create)
            DeliveryRepository.commit()
        except IntegrityError:
            DeliveryRepository.rollback()
            raise DeliveryConflictError(
                "Una o más comidas autorizadas ya fueron entregadas previamente."
            )
        except Exception:
            DeliveryRepository.rollback()
            raise

        # Retornar serializados
        results = []
        for d in deliveries_to_create:
            fresh = DeliveryRepository.get_by_id(d.id)
            results.append(DeliveryService._serialize_delivery(fresh or d))

        return results

    @staticmethod
    def get_delivery_detail(delivery_id: int) -> dict[str, Any]:
        """Obtiene el detalle completo de una entrega."""
        delivery = DeliveryRepository.get_by_id(delivery_id)
        if not delivery:
            raise DeliveryNotFoundError("La entrega solicitada no existe.")
        return DeliveryService._serialize_delivery(delivery)

    @staticmethod
    def list_deliveries(
        *,
        delivery_date: date | None = None,
        sector_id: int | None = None,
        meal_type_id: int | None = None,
        page: int = 1,
        per_page: int = 25,
    ) -> tuple[list[dict[str, Any]], int]:
        """Lista entregas paginadas con filtros."""
        deliveries, total = DeliveryRepository.list_deliveries(
            delivery_date=delivery_date,
            sector_id=sector_id,
            meal_type_id=meal_type_id,
            page=page,
            per_page=per_page,
        )
        return [DeliveryService._serialize_delivery(d) for d in deliveries], total

    @staticmethod
    def get_deliveries_summary(
        *,
        target_date: date | None = None,
        meal_type_id: int | None = None,
        sector_id: int | None = None,
    ) -> dict[str, Any]:
        """Obtiene el resumen de autorizaciones vs. entregas (GET /api/deliveries/summary).

        Discriminado por tipo de comida y tipo de menú.
        """
        the_date = target_date or today_ar()

        authorized_meals, _total = AuthorizationService.get_authorized_meals(
            specific_date=the_date,
            meal_type_id=meal_type_id,
            sector_id=sector_id,
        )

        by_meal: dict[str, dict[str, int]] = {}
        by_menu: dict[str, dict[str, int]] = {}

        total_authorized = len(authorized_meals)
        total_delivered = 0

        for item in authorized_meals:
            meal_name = item.get("meal_type") or str(item.get("meal_type_id"))
            menu_name = item.get("menu_type") or str(item.get("menu_type_id"))
            is_delivered = bool(item.get("is_delivered"))

            if meal_name not in by_meal:
                by_meal[meal_name] = {"authorized": 0, "delivered": 0}
            by_meal[meal_name]["authorized"] += 1

            if menu_name not in by_menu:
                by_menu[menu_name] = {"authorized": 0, "delivered": 0}
            by_menu[menu_name]["authorized"] += 1

            if is_delivered:
                total_delivered += 1
                by_meal[meal_name]["delivered"] += 1
                by_menu[menu_name]["delivered"] += 1

        return {
            "date": the_date.isoformat(),
            "sector_id": sector_id,
            "meal_type_id": meal_type_id,
            "total_authorized": total_authorized,
            "total_delivered": total_delivered,
            "total_pending": total_authorized - total_delivered,
            "by_meal": by_meal,
            "by_menu": by_menu,
        }
