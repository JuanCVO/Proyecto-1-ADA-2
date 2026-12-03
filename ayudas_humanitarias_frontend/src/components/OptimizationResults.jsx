import React from "react";

const number = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 6 });
const percent = new Intl.NumberFormat("es-CO", { style: "percent", maximumFractionDigits: 2 });

const statusLabels = {
  Optimal: "Óptima",
  Feasible: "Factible",
  LimitReached: "Límite alcanzado",
  Infeasible: "Sin solución factible",
  Unbounded: "No acotada",
  SolverError: "Error del solver"
};

const statusText = status => statusLabels[status] ?? "Sin estado";
const formatCoverage = value => value == null ? "Sin demanda" : percent.format(value);
const pairKey = (first, second) => JSON.stringify([first, second]);

function Metric({ label, children }) {
  return <div className="stat result-metric"><dt>{label}</dt><dd>{children}</dd></div>;
}

function CoverageChart({ title, items }) {
  return <section className="panel">
    <h3>{title}</h3>
    {items.length ? <ul className="coverage-chart">
      {items.map(({ id, name, coverage }) => <li key={id}>
        <span>{name}</span>
        {coverage != null && <meter min={0} max={1} value={coverage} aria-hidden="true" />}
        <strong>{formatCoverage(coverage)}</strong>
      </li>)}
    </ul> : <p className="result-empty">Sin datos de cobertura.</p>}
  </section>;
}

function ResultTable({ title, columns, rows, empty }) {
  return <section className="panel">
    <div className="panel-heading"><h3>{title}</h3></div>
    {rows.length ? <div className="table-wrap result-table" role="region" aria-label={title} tabIndex={0}>
      <table aria-label={title}>
        <thead><tr>{columns.map(label => <th key={label} scope="col">{label}</th>)}</tr></thead>
        <tbody>
          {rows.map(([key, ...cells]) => <tr key={key}>
            {cells.map((cell, index) => <td key={columns[index]}>{cell}</td>)}
          </tr>)}
        </tbody>
      </table>
    </div> : <p className="result-empty">{empty}</p>}
  </section>;
}

function stageTime(seconds) {
  return seconds == null ? "—" : `${number.format(seconds)} s`;
}

function exportResults(result, scenario) {
  const payload = { scenarioName: scenario.scenarioName ?? null, result };
  const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "resultados_optimizacion.json";
  link.click();
  URL.revokeObjectURL(url);
}

function SolverDetails({ result }) {
  const model = result.model;
  return <section className="panel">
    <h3>Datos de la ejecución</h3>
    <dl className="solver-metrics">
      <div><dt>Etapa de cobertura</dt><dd>{statusText(result.coverage_status)}</dd></div>
      <div><dt>Etapa de costo</dt><dd>{result.cost_status ? statusText(result.cost_status) : "Omitida"}</dd></div>
      <div><dt>Variables totales</dt><dd>{number.format(model.variable_count)}</dd></div>
      <div><dt>Variables enteras</dt><dd>{number.format(model.integer_variable_count)}</dd></div>
      <div><dt>Restricciones de cobertura</dt><dd>{number.format(model.constraint_count)}</dd></div>
      <div><dt>Restricciones de costo</dt><dd>{model.cost_constraint_count ?? "—"}</dd></div>
      <div><dt>Tiempo del solver</dt><dd>{number.format(model.solve_time_seconds)} s</dd></div>
      <div><dt>Tiempo cobertura / costo</dt><dd>{stageTime(model.coverage_time_seconds)} / {stageTime(model.cost_time_seconds)}</dd></div>
      <div><dt>Nodos B&amp;B cobertura / costo</dt><dd>{model.coverage_mip_nodes ?? "—"} / {model.cost_mip_nodes ?? "—"}</dd></div>
    </dl>
  </section>;
}

export default function OptimizationResults({ optimization, currentScenario, busy }) {
  if (busy || !optimization) {
    return <div className="content">
      <section className="panel">
        <p className="result-empty" role="status">
          {busy ? "Optimizando el escenario…" : "Envía un escenario a optimización para consultar los resultados."}
        </p>
      </section>
    </div>;
  }

  const { result, scenario } = optimization;
  return <div className="content result-view">
    <div className="section-intro result-heading">
      <h2>{scenario.scenarioName || "Escenario optimizado"}</h2>
      <button className="btn btn-light" onClick={() => exportResults(result, scenario)}>Exportar resultados (JSON)</button>
    </div>
    {scenario !== currentScenario && <p className="result-note" role="status">
      Estos resultados corresponden a una versión anterior del escenario. Vuelve a optimizar para actualizarlos.
    </p>}
    {!result.verified && <p className="result-note" role="status">
      El solver terminó sin una solución verificada.
    </p>}
    {result.status === "Feasible" && <p className="result-note" role="status">
      Se encontró una solución factible. Queda pendiente confirmar el óptimo.
    </p>}
    <dl className="stats-grid">
      <Metric label="Estado de la solución">{statusText(result.status)}</Metric>
      {result.verified && <>
        <Metric label="Cobertura global">{formatCoverage(result.global_coverage)}</Metric>
        <Metric label="Objetivo ponderado (0 a 1)">{number.format(result.objective_value)}</Metric>
        <Metric label="Costo total de transporte">{number.format(result.transport_cost)} {result.currency}</Metric>
      </>}
    </dl>
    {result.verified && <DistributionDetails result={result} scenario={scenario} />}
    <SolverDetails result={result} />
  </div>;
}

function DistributionDetails({ result, scenario }) {
  const centers = new Map(scenario.centers.map(center => [center.id, center.name]));
  const zones = new Map(scenario.zones.map(zone => [zone.id, zone.name]));
  const aids = new Map(scenario.aidTypes.map(aid => [aid.id, aid]));
  const centerName = id => centers.get(id) ?? id;
  const zoneName = id => zones.get(id) ?? id;
  const aidName = id => aids.get(id)?.name ?? id;
  const quantity = (value, id) => [number.format(value), aids.get(id)?.unit].filter(Boolean).join(" ");

  const sentByCenter = new Map();
  for (const shipment of result.shipments) {
    const key = pairKey(shipment.center_id, shipment.aid_id);
    sentByCenter.set(key, (sentByCenter.get(key) ?? 0) + shipment.quantity);
  }
  const shortages = new Map(result.unmet_demand.map(row => [
    pairKey(row.zone_id, row.aid_id), row.quantity
  ]));
  const loadByCenter = new Map();
  for (const route of result.routes_used) {
    loadByCenter.set(route.center_id, (loadByCenter.get(route.center_id) ?? 0) + route.load);
  }
  const byAid = new Map(scenario.aidTypes.map(aid => [aid.id, { demand: 0, delivered: 0 }]));
  for (const row of result.receipts) {
    const totals = byAid.get(row.aid_id) ?? { demand: 0, delivered: 0 };
    totals.demand += row.demand;
    totals.delivered += row.quantity;
    byAid.set(row.aid_id, totals);
  }

  return <>
    <div className="two-col result-charts">
      <CoverageChart title="Cobertura por zona" items={result.coverage_by_zone.map(row => ({
        id: row.zone_id, name: zoneName(row.zone_id), coverage: row.coverage
      }))} />
      <CoverageChart title="Cobertura por tipo de ayuda" items={result.coverage_by_aid.map(row => ({
        id: row.aid_id, name: aidName(row.aid_id), coverage: row.coverage
      }))} />
    </div>
    <ResultTable title="Demanda atendida y no atendida por tipo de ayuda"
      columns={["Tipo de ayuda", "Demandado", "Atendido", "No atendido", "Cobertura"]}
      empty="Sin datos de demanda."
      rows={[...byAid].map(([id, totals]) => [
        id, aidName(id), quantity(totals.demand, id), quantity(totals.delivered, id),
        quantity(Math.max(0, totals.demand - totals.delivered), id),
        formatCoverage(totals.demand ? totals.delivered / totals.demand : null)
      ])}
    />
    <CoverageChart title={`Uso de la capacidad de despacho (${result.load_unit})`}
      items={scenario.centers.filter(center => center.active).map(center => {
        const capacity = Number(center.dispatchCapacity);
        const load = loadByCenter.get(center.id) ?? 0;
        return {
          id: center.id,
          name: `${center.name} · ${number.format(load)} de ${number.format(capacity)}`,
          coverage: capacity > 0 ? Math.min(1, load / capacity) : null
        };
      })} />
    <ResultTable title="Demanda y entregas por zona"
      columns={["Zona", "Tipo de ayuda", "Demandado", "Atendido", "Pendiente"]}
      empty="Sin datos de demanda."
      rows={result.receipts.map(row => {
        const key = pairKey(row.zone_id, row.aid_id);
        return [
          key, zoneName(row.zone_id), aidName(row.aid_id), quantity(row.demand, row.aid_id),
          quantity(row.quantity, row.aid_id), quantity(shortages.get(key) ?? 0, row.aid_id)
        ];
      })}
    />
    <ResultTable title="Despacho e inventario por centro"
      columns={["Centro", "Tipo de ayuda", "Enviado", "Inventario restante"]}
      empty="Sin datos de inventario."
      rows={result.remaining_inventory.map(row => {
        const key = pairKey(row.center_id, row.aid_id);
        return [
          key, centerName(row.center_id), aidName(row.aid_id),
          quantity(sentByCenter.get(key) ?? 0, row.aid_id), quantity(row.quantity, row.aid_id)
        ];
      })}
    />
    <ResultTable title="Detalle de envíos"
      columns={["Ruta", "Centro de origen", "Zona de destino", "Tipo de ayuda", "Cantidad"]}
      empty="No se realizaron envíos."
      rows={result.shipments.map(row => [
        pairKey(row.route_id, row.aid_id), row.route_id, centerName(row.center_id),
        zoneName(row.zone_id), aidName(row.aid_id), quantity(row.quantity, row.aid_id)
      ])}
    />
    <ResultTable title="Rutas utilizadas"
      columns={["Ruta", "Centro de origen", "Zona de destino", "Carga", "Costo"]}
      empty="No se usaron rutas."
      rows={result.routes_used.map(row => [
        row.route_id, row.route_id, centerName(row.center_id), zoneName(row.zone_id),
        number.format(row.load) + " " + result.load_unit,
        number.format(row.cost) + " " + result.currency
      ])}
    />
  </>;
}
