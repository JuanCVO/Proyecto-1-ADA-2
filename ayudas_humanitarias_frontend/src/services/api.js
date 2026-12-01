const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

/**
 * Contrato provisional de integración.
 * Ajustar rutas y nombres cuando el equipo acuerde los endpoints definitivos.
 */
export async function sendScenarioToBackend(scenario) {
  const response = await fetch(`${API_URL}/scenarios/optimize`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(scenario)
  });

  if (!response.ok) {
    const message = await response.text();
    throw new Error(`El backend respondió ${response.status}: ${message}`);
  }
  return response.json();
}

export { API_URL };
