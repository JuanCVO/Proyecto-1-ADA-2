const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

const LIST_LABELS = {
  aidTypes: "Tipo de ayuda",
  priorities: "Prioridad",
  centers: "Centro",
  zones: "Zona",
  routes: "Ruta"
};

const FIELD_LABELS = {
  dispatchCapacity: "capacidad de despacho",
  inventory: "inventario",
  reserve: "reserva",
  demand: "demanda",
  capacity: "capacidad",
  cost: "costo",
  available: "estado de la ruta",
  active: "estado del centro",
  weight: "peso",
  priorityId: "prioridad",
  centerId: "centro de origen",
  zoneId: "zona de destino",
  loadPerUnit: "carga por unidad",
  indivisible: "indivisibilidad",
  transportBudget: "presupuesto de transporte",
  id: "identificador"
};

/** Traduce un error de validación de Pydantic a un mensaje en español. */
function describeIssue(issue) {
  const ctx = issue.ctx || {};
  switch (issue.type) {
    case "missing": return "es un campo obligatorio";
    case "greater_than_equal": return `debe ser mayor o igual a ${ctx.ge}`;
    case "greater_than": return `debe ser mayor que ${ctx.gt}`;
    case "finite_number": return "debe ser un número finito";
    case "float_type":
    case "float_parsing": return "debe ser un número";
    case "bool_type":
    case "bool_parsing": return "debe ser verdadero o falso";
    case "string_type": return "debe ser un texto";
    case "string_pattern_mismatch": return "no puede estar vacío";
    case "list_type": return "debe ser una lista";
    case "dict_type": return "debe ser un objeto con cantidades por tipo de ayuda";
    default: return String(issue.msg || "valor inválido").replace(/^Value error, /, "");
  }
}

/** Convierte la ubicación del error (loc) en una referencia legible del escenario. */
function describeLocation(loc, scenario) {
  const path = loc[0] === "body" ? loc.slice(1) : loc;
  if (!path.length) return "";
  const [list, index, field, key] = path;
  if (LIST_LABELS[list] && Number.isInteger(index)) {
    const item = scenario?.[list]?.[index];
    const name = item?.name || item?.id || `#${index + 1}`;
    const parts = [`${LIST_LABELS[list]} "${name}"`];
    if (field) parts.push(FIELD_LABELS[field] || field);
    if (key !== undefined) {
      const aid = scenario?.aidTypes?.find(a => a.id === key);
      parts.push(aid?.name || key);
    }
    return parts.join(" · ");
  }
  return path.map(part => FIELD_LABELS[part] || part).join(" · ");
}

export function formatBackendError(status, body, scenario) {
  const detail = body?.detail;
  if (status === 422 && Array.isArray(detail)) {
    const lines = detail.map(issue => {
      const where = describeLocation(issue.loc || [], scenario);
      const what = describeIssue(issue);
      return where ? `${where}: ${what}` : what.charAt(0).toUpperCase() + what.slice(1);
    });
    return `El backend rechazó el escenario. ${lines.join(". ")}.`;
  }
  if (typeof detail === "string") return detail;
  return `El backend respondió con el código ${status}.`;
}

export async function sendScenarioToBackend(scenario) {
  let response;
  try {
    response = await fetch(`${API_URL}/scenarios/optimize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(scenario)
    });
  } catch {
    throw new Error(`No hay conexión con el backend en ${API_URL}. Verifica que el servidor esté iniciado.`);
  }

  if (!response.ok) {
    let body = null;
    try {
      body = await response.json();
    } catch {
      // La respuesta no es JSON; se usa solo el código de estado.
    }
    throw new Error(formatBackendError(response.status, body, scenario));
  }
  return response.json();
}

export { API_URL };
