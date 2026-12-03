import React, { useState } from "react";
import {
  Building2, MapPin, Route, Package, Inbox, Star, Search, Plus, FileUp,
  PanelLeftClose, PanelLeftOpen, Image, Settings2, Save, Play, Network,
  SlidersHorizontal, ChartPie, X, CircleAlert, Check, LoaderCircle, Pencil,
} from "lucide-react";

const views = [
  ["dashboard", "Escenario", Inbox, "blue"],
  ["centers", "Centros", Building2, "amber"],
  ["zones", "Zonas", MapPin, "purple"],
  ["routes", "Rutas", Route, "emerald"],
  ["aid", "Tipos de ayuda", Package, "rose"],
  ["results", "Propuesta", Star, "gold"],
];
const tabs = [["all", "Resumen"], ["centers", "Centros"], ["zones", "Zonas"], ["routes", "Rutas"], ["results", "Propuesta"]];
const number = new Intl.NumberFormat("es-CO", { maximumFractionDigits: 2 });

export default function Workspace({ scenario, active, setActive, optimization, busy, errors,
  notice, onDismiss, onSave, onOptimize, onImport, onNew, children }) {
  const [collapsed, setCollapsed] = useState(false);
  const [scenic, setScenic] = useState(true);
  const [query, setQuery] = useState("");
  const [adding, setAdding] = useState(false);
  const [filter, setFilter] = useState("all");
  const [favorites, setFavorites] = useState(new Set());
  const currentResult = optimization?.scenario === scenario ? optimization.result : null;
  const counts = {
    dashboard: scenario.centers.length + scenario.zones.length + scenario.routes.length,
    centers: scenario.centers.length, zones: scenario.zones.length, routes: scenario.routes.length,
    aid: scenario.aidTypes.length, results: currentResult?.shipments?.length ?? 0,
  };
  const selectedView = views.find(([id]) => id === active);
  const HeaderIcon = selectedView?.[2] ?? Settings2;
  const title = active === "dashboard" ? "Escenario activo" : selectedView?.[1] ?? "Escenarios";
  const coverage = currentResult?.verified && currentResult.global_coverage != null
    ? `${currentResult.status === "Optimal" ? "Cobertura óptima" : "Cobertura"}: ${number.format(currentResult.global_coverage * 100)} %`
    : optimization && !currentResult ? "Cambios sin optimizar" : "Sin optimizar";

  function navigate(id) {
    setActive(id);
    setAdding(false);
    setQuery("");
  }
  function toggleFavorite(key) {
    setFavorites(previous => {
      const next = new Set(previous);
      if (next.has(key)) next.delete(key); else next.add(key);
      return next;
    });
  }

  return <div className={`workspace ${collapsed ? "sidebar-collapsed" : ""} ${scenic ? "scenic" : "plain"}`}>
    <div className="landscape" aria-hidden="true" />
    <aside className="sidebar" aria-label="Navegación del escenario">
      <div className="sidebar-surface">
        <div className="sidebar-brand">
          <span className="brand-name">AyudaOptima</span>
          <div className="mobile-tools">
            <button className="icon-btn" onClick={onNew} aria-label="Crear escenario" title="Nuevo escenario"><Plus size={18} /></button>
            <button className="icon-btn" onClick={() => navigate("scenario")} aria-label="Archivos del escenario" title="Archivos del escenario"><Settings2 size={18} /></button>
          </div>
          <button className="icon-btn collapse-button" onClick={() => setCollapsed(!collapsed)} aria-label={collapsed ? "Expandir barra lateral" : "Contraer barra lateral"} title={collapsed ? "Expandir barra lateral" : "Contraer barra lateral"}>
            {collapsed ? <PanelLeftOpen size={18} /> : <PanelLeftClose size={18} />}
          </button>
        </div>
        <label className="sidebar-search">
          <Search size={17} />
          <input aria-label="Buscar nodos o rutas" placeholder="Buscar nodos o rutas…" value={query} onChange={event => { setQuery(event.target.value); setActive("dashboard"); setFilter("all"); }} />
        </label>
        <span className="nav-label">Vistas del modelo</span>
        <nav aria-label="Vistas principales">
          {views.map(([id, label, Icon, color]) => <button key={id} className={`nav-item ${active === id ? "selected" : ""}`} onClick={() => navigate(id)} aria-current={active === id ? "page" : undefined} title={label}>
            <span className={`nav-icon ${color}`}><Icon size={15} /></span>
            <span className="nav-name">{label}</span><span className="nav-count">{counts[id]}</span>
          </button>)}
        </nav>
        <div className="scenario-links">
          <div className="sidebar-section-heading"><span>Escenarios</span><button className="icon-btn" onClick={onNew} aria-label="Nuevo escenario" title="Nuevo escenario"><Plus size={16} /></button></div>
          <button className="scenario-link current" onClick={() => navigate("dashboard")} title={scenario.scenarioName || "Escenario sin nombre"}><span className="scenario-dot" /><span>{scenario.scenarioName || "Escenario sin nombre"}</span></button>
          <button className="scenario-link" onClick={onImport}><FileUp size={14} /><span>Importar escenario</span></button>
          <button className={`scenario-link ${active === "scenario" ? "current" : ""}`} onClick={() => navigate("scenario")}><Settings2 size={14} /><span>Gestionar archivos</span></button>
        </div>
        <div className="sidebar-bottom">
          <button className="icon-btn" aria-label={scenic ? "Usar fondo liso" : "Usar fondo de paisaje"} title="Cambiar fondo" onClick={() => setScenic(!scenic)}><Image size={18} /></button>
          <button className="icon-btn" aria-label="Configuración del escenario" title="Configuración del escenario" onClick={() => navigate("scenario")}><Settings2 size={18} /></button>
          <button className="icon-btn save-button" aria-label="Guardar escenario" title="Guardar escenario en este navegador" onClick={onSave}><Save size={18} /></button>
        </div>
      </div>
    </aside>

    <main className={`main ${active === "dashboard" ? "overview-main" : "editor-main"}`}>
      <div className="main-inner">
        <header className="workspace-heading">
          <div className="heading-title"><span className={`heading-icon ${selectedView?.[3] ?? "blue"}`}><HeaderIcon size={18} /></span><h1>{title}</h1></div>
          <span className="coverage-badge" role="status">{busy ? "Optimizando…" : coverage}</span>
        </header>

        <div className="quick-bar">
          <button className="quick-entry" onClick={() => setAdding(!adding)} aria-expanded={adding} aria-controls="quick-create-menu"><Plus size={20} /><span>Registrar centro, zona afectada o ruta…</span></button>
          <button className="icon-btn" onClick={onImport} aria-label="Cargar archivo de escenario" title="Cargar escenario JSON"><FileUp size={19} /></button>
          <button className="icon-btn run-button" onClick={onOptimize} disabled={busy} aria-label="Ejecutar optimización" title="Ejecutar optimización">{busy ? <LoaderCircle className="spin" size={21} /> : <Play size={21} fill="currentColor" />}</button>
        </div>
        {adding && <div className="quick-create-menu" id="quick-create-menu">
          {[['centers', 'Registrar centro', Building2], ['zones', 'Registrar zona', MapPin], ['routes', 'Registrar ruta', Route], ['aid', 'Registrar ayuda', Package]].map(([id, label, Icon]) => <button key={id} onClick={() => navigate(id)}><Icon size={17} />{label}</button>)}
        </div>}

        {notice && <div className={`notice ${notice.type}`} role={notice.type === "error" ? "alert" : "status"}>
          {notice.type === "error" ? <CircleAlert size={18} /> : <Check size={18} />}<span>{notice.text}</span><button className="icon-btn" onClick={onDismiss} aria-label="Cerrar mensaje"><X size={17} /></button>
        </div>}

        {active === "dashboard" ? <>
          <div className="filter-tabs" role="group" aria-label="Capas del escenario">
            {tabs.map(([id, label]) => <button key={id} aria-pressed={filter === id} className={filter === id ? "selected" : ""} onClick={() => setFilter(id)}>{label}</button>)}
          </div>
          <ScenarioList scenario={scenario} result={currentResult} filter={filter} query={query} favorites={favorites} toggleFavorite={toggleFavorite} navigate={navigate} />
          {errors.length > 0 && <button className="validation-alert" onClick={() => navigate("scenario")}><CircleAlert size={17} />{errors.length} observaciones por corregir. Revisar escenario.</button>}
        </> : children}
      </div>
    </main>

    <div className="floating-dock" role="toolbar" aria-label="Herramientas de optimización">
      <button className="icon-btn" onClick={() => { navigate("dashboard"); setFilter("all"); }} aria-label="Vista de red y rutas" title="Vista del escenario"><Network size={20} /></button>
      <button className="icon-btn run-button" disabled={busy} onClick={onOptimize} aria-label="Ejecutar modelo" title="Ejecutar modelo">{busy ? <LoaderCircle className="spin" size={22} /> : <Play size={22} />}</button>
      <span className="dock-divider" />
      <button className="icon-btn" onClick={() => navigate("centers")} aria-label="Editar inventarios y capacidades" title="Editar inventarios y capacidades"><SlidersHorizontal size={19} /></button>
      <button className="icon-btn" onClick={() => navigate("results")} aria-label="Resumen de cobertura" title="Resultados y cobertura"><ChartPie size={20} /></button>
      <button className="icon-btn" onClick={onSave} aria-label="Guardar cambios" title="Guardar cambios"><Save size={18} /></button>
    </div>
  </div>;
}

function ScenarioList({ scenario, result, filter, query, favorites, toggleFavorite, navigate }) {
  const centerNames = new Map(scenario.centers.map(c => [c.id, c.name || c.id]));
  const zoneNames = new Map(scenario.zones.map(z => [z.id, z.name || z.id]));
  const priorities = new Map(scenario.priorities.map(p => [p.id, p.name || p.id]));
  const aids = new Map(scenario.aidTypes.map(a => [a.id, a]));
  const load = quantities => Object.entries(quantities || {}).reduce((sum, [id, qty]) => sum + Number(qty) * (aids.get(id)?.loadPerUnit ?? 1), 0);
  const unit = scenario.loadUnit || "UCE";
  const rows = [
    ...scenario.centers.map(c => ({key: `center:${c.id}`, type: "centers", color: "amber", name: c.name || c.id,
      detail: `${number.format(load(c.inventory))} ${unit} en inventario · ${c.active ? 'Activo' : 'Inactivo'}`})),
    ...scenario.zones.map(z => ({key: `zone:${z.id}`, type: "zones", color: "purple", name: z.name || z.id,
      detail: `Demanda: ${number.format(load(z.demand))} ${unit} · Prioridad ${priorities.get(z.priorityId) || 'sin asignar'}`})),
    ...scenario.routes.map(r => ({key: `route:${r.id}`, type: "routes", color: r.available ? "emerald" : "red", name: `Ruta ${r.id} · ${centerNames.get(r.centerId)} → ${zoneNames.get(r.zoneId)}`,
      detail: `${r.available ? 'Disponible' : 'Bloqueada'} · Capacidad ${number.format(r.capacity)} ${unit}`})),
    ...(result?.verified ? result.shipments.map(s => ({key: `shipment:${JSON.stringify([s.route_id, s.aid_id])}`, type: "results", color: "blue",
      name: `${centerNames.get(s.center_id)} → ${zoneNames.get(s.zone_id)}`,
      detail: `${aids.get(s.aid_id)?.name || s.aid_id}: ${number.format(s.quantity)} ${aids.get(s.aid_id)?.unit || ''} · ${s.route_id}`})) : []),
  ];
  const normalize = text => text.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const matching = rows.filter(row => (filter === "all" || row.type === filter) && normalize(`${row.name} ${row.detail}`).includes(normalize(query.trim())));
  const heading = {all: "Red y propuesta de distribución", centers: "Centros de almacenamiento", zones: "Zonas afectadas", routes: "Rutas y capacidades", results: "Propuesta de distribución"}[filter];
  return <section className="scenario-list-section" aria-label="Elementos del escenario">
    <div className="list-heading"><h2>{heading}</h2><span>{matching.length} elementos</span></div>
    {matching.length ? <ul className="scenario-list">
      {matching.map(row => <li key={row.key}>
        <span className={`row-marker ${row.color}`} aria-hidden="true"><span /></span>
        <button className="row-content" onClick={() => navigate(row.type)} title={row.type === "results" ? "Ver resultados completos" : "Abrir gestión"}><span>{row.name}</span><small>{row.detail}</small></button>
        <button className={`icon-btn star-toggle ${favorites.has(row.key) ? "starred" : ""}`} aria-label={`${favorites.has(row.key) ? 'Quitar destacado de' : 'Destacar'} ${row.name}`} aria-pressed={favorites.has(row.key)} title="Destacar en esta vista" onClick={() => toggleFavorite(row.key)}><Star size={19} fill={favorites.has(row.key) ? "currentColor" : "none"} /></button>
      </li>)}
    </ul> : <div className="empty-list"><Inbox size={28} /><p>{query ? "No hay elementos que coincidan con tu búsqueda." : filter === "results" ? "Ejecuta la optimización para consultar la propuesta de distribución." : "Todavía no hay elementos en esta vista."}</p></div>}
    {filter !== "all" && filter !== "results" && <button className="list-edit-button" onClick={() => navigate(filter)}><Pencil size={15} />Gestionar {tabs.find(([id]) => id === filter)?.[1].toLowerCase()}</button>}
  </section>;
}
