from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    Field,
    FiniteFloat,
    StrictBool,
    StringConstraints,
    model_validator,
)


def reject_boolean(value):
    if isinstance(value, bool):
        raise ValueError("se esperaba un número")
    return value


Number = Annotated[FiniteFloat, BeforeValidator(reject_boolean)]
Quantity = Annotated[Number, Field(ge=0)]
Positive = Annotated[Number, Field(gt=0)]
Id = Annotated[str, StringConstraints(pattern=r"\S")]


class Aid(BaseModel):
    id: Id
    indivisible: StrictBool = False
    loadPerUnit: Positive = 1


class Priority(BaseModel):
    id: Id
    weight: Positive


class Center(BaseModel):
    id: Id
    active: StrictBool
    dispatchCapacity: Quantity
    inventory: dict[Id, Quantity] = Field(default_factory=dict)
    reserve: dict[Id, Quantity] = Field(default_factory=dict)


class Zone(BaseModel):
    id: Id
    priorityId: Id
    demand: dict[Id, Quantity] = Field(default_factory=dict)


class Route(BaseModel):
    id: Id
    centerId: Id
    zoneId: Id
    available: StrictBool
    capacity: Quantity
    cost: Quantity


class Scenario(BaseModel):
    aidTypes: list[Aid]
    priorities: list[Priority]
    centers: list[Center]
    zones: list[Zone]
    routes: list[Route]
    loadUnit: Id = "UCE"
    currency: Id = "COP"
    transportBudget: Quantity | None = None

    @model_validator(mode="after")
    def check_references(self):
        for field in ("aidTypes", "priorities", "centers", "zones", "routes"):
            ids = [item.id for item in getattr(self, field)]
            if len(set(ids)) != len(ids):
                raise ValueError(f"Identificador repetido en {field}")

        aid_types = {aid.id: aid for aid in self.aidTypes}
        priorities = {priority.id for priority in self.priorities}
        centers = {center.id for center in self.centers}
        zones = {zone.id for zone in self.zones}
        for aid in self.aidTypes:
            if self.loadUnit != "UCE" and "loadPerUnit" not in aid.model_fields_set:
                raise ValueError(f"{aid.id}: falta el factor de carga en {self.loadUnit}")

        for center in self.centers:
            check_quantities(center.inventory, aid_types, f"{center.id}.inventory")
            check_quantities(center.reserve, aid_types, f"{center.id}.reserve")
            for aid_id, reserve in center.reserve.items():
                if reserve > center.inventory.get(aid_id, 0):
                    raise ValueError(f"{center.id}: la reserva de {aid_id} supera el inventario")

        for zone in self.zones:
            if zone.priorityId not in priorities:
                raise ValueError(f"{zone.id}: prioridad desconocida ({zone.priorityId})")
            check_quantities(zone.demand, aid_types, f"{zone.id}.demand")

        pairs = set()
        for route in self.routes:
            if route.centerId not in centers or route.zoneId not in zones:
                raise ValueError(f"{route.id}: centro o zona desconocidos")
            pair = (route.centerId, route.zoneId)
            if pair in pairs:
                raise ValueError(f"{route.id}: ya existe una ruta entre esos extremos")
            pairs.add(pair)
        return self


def check_quantities(quantities: dict[str, float], aid_types: dict[str, Aid], label: str):
    for aid_id, quantity in quantities.items():
        if aid_id not in aid_types:
            raise ValueError(f"{label}: tipo de ayuda desconocido ({aid_id})")
        if aid_types[aid_id].indivisible and not quantity.is_integer():
            raise ValueError(f"{label}: la cantidad de {aid_id} debe ser entera")
