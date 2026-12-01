export function validateScenario(s) {
  const errors = [];
  const requiredArrays = ["aidTypes", "priorities", "centers", "zones", "routes"];

  requiredArrays.forEach((key) => {
    if (!Array.isArray(s[key])) errors.push(`El campo ${key} debe ser una lista.`);
  });
  if (errors.length) return errors;

  const uniqueIds = (items, label) => {
    const ids = items.map(x => x.id);
    if (ids.some(id => !id)) errors.push(`Todos los registros de ${label} deben tener identificador.`);
    if (new Set(ids).size !== ids.length) errors.push(`Hay identificadores repetidos en ${label}.`);
  };

  uniqueIds(s.aidTypes, "tipos de ayuda");
  uniqueIds(s.priorities, "prioridades");
  uniqueIds(s.centers, "centros");
  uniqueIds(s.zones, "zonas");
  uniqueIds(s.routes, "rutas");

  s.aidTypes.forEach(a => {
    if (!a.name?.trim()) errors.push(`El tipo de ayuda ${a.id} no tiene nombre.`);
    if (!a.unit?.trim()) errors.push(`El tipo de ayuda ${a.name || a.id} no tiene unidad.`);
  });

  s.priorities.forEach(p => {
    if (!p.name?.trim()) errors.push(`La prioridad ${p.id} no tiene nombre.`);
    if (!Number.isFinite(Number(p.weight)) || Number(p.weight) <= 0)
      errors.push(`El peso de la prioridad ${p.name || p.id} debe ser mayor que cero.`);
  });

  s.centers.forEach(c => {
    if (!c.name?.trim()) errors.push(`El centro ${c.id} no tiene nombre.`);
    if (!Number.isFinite(Number(c.dispatchCapacity)) || Number(c.dispatchCapacity) < 0)
      errors.push(`La capacidad de despacho de ${c.name || c.id} no puede ser negativa.`);
    Object.entries(c.inventory || {}).forEach(([aid, qty]) => {
      if (!s.aidTypes.some(a => a.id === aid)) errors.push(`${c.name}: inventario asociado a ayuda inexistente (${aid}).`);
      if (!Number.isFinite(Number(qty)) || Number(qty) < 0) errors.push(`${c.name}: inventario inválido para ${aid}.`);
      const aidType = s.aidTypes.find(a => a.id === aid);
      if (aidType?.indivisible && !Number.isInteger(Number(qty))) errors.push(`${c.name}: el inventario de ${aidType.name} debe ser entero.`);
    });
  });

  s.zones.forEach(z => {
    if (!z.name?.trim()) errors.push(`La zona ${z.id} no tiene nombre.`);
    if (!Number.isFinite(Number(z.population)) || Number(z.population) < 0)
      errors.push(`La población de ${z.name || z.id} no puede ser negativa.`);
    if (!s.priorities.some(p => p.id === z.priorityId))
      errors.push(`${z.name}: debe seleccionar una prioridad existente.`);
    Object.entries(z.demand || {}).forEach(([aid, qty]) => {
      if (!s.aidTypes.some(a => a.id === aid)) errors.push(`${z.name}: demanda asociada a ayuda inexistente (${aid}).`);
      if (!Number.isFinite(Number(qty)) || Number(qty) < 0) errors.push(`${z.name}: demanda inválida para ${aid}.`);
      const aidType = s.aidTypes.find(a => a.id === aid);
      if (aidType?.indivisible && !Number.isInteger(Number(qty))) errors.push(`${z.name}: la demanda de ${aidType.name} debe ser entera.`);
    });
  });

  s.routes.forEach(r => {
    if (s.routes.filter(x => x.centerId === r.centerId && x.zoneId === r.zoneId).length > 1)
      errors.push(`Existe más de una ruta registrada para el mismo centro y zona (${r.centerId} → ${r.zoneId}).`);
    if (!s.centers.some(c => c.id === r.centerId)) errors.push(`La ruta ${r.id} referencia un centro inexistente.`);
    if (!s.zones.some(z => z.id === r.zoneId)) errors.push(`La ruta ${r.id} referencia una zona inexistente.`);
    if (!Number.isFinite(Number(r.cost)) || Number(r.cost) < 0) errors.push(`La ruta ${r.id} tiene un costo inválido.`);
    if (!Number.isFinite(Number(r.capacity)) || Number(r.capacity) < 0) errors.push(`La ruta ${r.id} tiene una capacidad inválida.`);
  });

  return errors;
}
