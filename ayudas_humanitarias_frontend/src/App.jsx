import React, { useMemo, useRef, useState } from "react";
import { CircleAlert, Download, FileUp, Package, Plus, ShieldCheck, Trash2, Upload } from "lucide-react";
import { sampleScenario } from "./data/sampleScenario";
import { validateScenario } from "./utils/validation";
import { sendScenarioToBackend } from "./services/api";
import OptimizationResults from "./components/OptimizationResults";
import Workspace from "./components/Workspace";

const clone = (x) => JSON.parse(JSON.stringify(x));
function Field({ label, children }) {
  return <label className="field"><span>{label}</span>{children}</label>;
}

export default function App() {
  const [scenario, setScenario] = useState(() => {
    try {
      const saved = localStorage.getItem("humanAidScenario");
      const parsed = saved ? JSON.parse(saved) : null;
      if (parsed && ["aidTypes", "priorities", "centers", "zones", "routes"].every(key => Array.isArray(parsed[key]))) {
        validateScenario(parsed);
        return parsed;
      }
      return clone(sampleScenario);
    } catch {
      return clone(sampleScenario);
    }
  });
  const [active, setActive] = useState("dashboard");
  const [notice, setNotice] = useState(null);
  const [busy, setBusy] = useState(false);
  const [optimization, setOptimization] = useState(null);
  const fileRef = useRef(null);

  const update = (key, value) => setScenario(prev => ({ ...prev, [key]: value }));
  const persist = () => {
    try {
      localStorage.setItem("humanAidScenario", JSON.stringify(scenario));
      setNotice({ type: "success", text: "Escenario guardado en este navegador." });
    } catch {
      setNotice({ type: "error", text: "No se pudo guardar en este navegador. Puedes exportar el escenario desde Gestionar archivos." });
    }
  };
  const errors = useMemo(() => validateScenario(scenario), [scenario]);
  const createScenario = () => {
    if (!window.confirm("¿Crear un escenario vacío? Guarda o exporta primero los cambios que quieras conservar.")) return;
    setScenario({ ...clone(sampleScenario), scenarioName: "Nuevo escenario", centers: [], zones: [], routes: [] });
    setOptimization(null);
    setActive("dashboard");
    setNotice({ type: "success", text: "Escenario creado. Registra los centros, las zonas y sus rutas." });
  };

  const importFile = async (file) => {
    try {
      const parsed = JSON.parse(await file.text());
      const validation = validateScenario(parsed);
      if (validation.length) {
        setNotice({ type: "error", text: `Archivo inválido: ${validation.slice(0, 3).join(" ")}` });
        return;
      }
      setScenario(parsed);
      setNotice({ type: "success", text: "Escenario importado y validado correctamente." });
    } catch {
      setNotice({ type: "error", text: "No se pudo leer el archivo. Verifica que sea un JSON válido." });
    }
  };

  const exportFile = () => {
    const blob = new Blob([JSON.stringify(scenario, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "escenario_ayudas_humanitarias.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const optimize = async () => {
    if (errors.length) {
      setNotice({ type: "error", text: `Corrige los ${errors.length} errores de validación antes de enviar.` });
      return;
    }
    setNotice(null);
    setBusy(true);
    setActive("results");
    try {
      const result = await sendScenarioToBackend(scenario);
      setOptimization({ result, scenario });
    } catch (e) {
      setNotice({ type: "error", text: "No se pudo obtener un resultado. " + e.message });
    } finally {
      setBusy(false);
    }
  };

  return <>
    <Workspace scenario={scenario} active={active} setActive={setActive} optimization={optimization}
      busy={busy} errors={errors} notice={notice} onDismiss={() => setNotice(null)}
      onSave={persist} onOptimize={optimize} onImport={() => fileRef.current?.click()} onNew={createScenario}>
      {active === "centers" && <Centers scenario={scenario} update={update}/>}
      {active === "aid" && <Aid scenario={scenario} update={update}/>}
      {active === "zones" && <Zones scenario={scenario} update={update}/>}
      {active === "routes" && <Routes scenario={scenario} update={update}/>}
      {active === "scenario" && <ScenarioPage scenario={scenario} errors={errors} fileRef={fileRef} exportFile={exportFile} setScenario={setScenario}/>}
      {active === "results" && <OptimizationResults optimization={optimization} currentScenario={scenario} busy={busy}/>}
    </Workspace>
    <input ref={fileRef} hidden type="file" accept=".json,application/json" aria-label="Archivo de escenario" onChange={event => {
      const file = event.target.files?.[0];
      if (file) importFile(file);
      event.target.value = "";
    }}/>
  </>;
}

function Centers({ scenario, update }) {
  const [form, setForm] = useState({name:"",dispatchCapacity:100});
  const add = () => {
    if (!form.name.trim() || Number(form.dispatchCapacity) < 0) return;
    update("centers", [...scenario.centers, {id:`C${Date.now()}`,name:form.name.trim(),active:true,dispatchCapacity:Number(form.dispatchCapacity),inventory:{}}]);
    setForm({name:"",dispatchCapacity:100});
  };
  const patch = (id, changes) => update("centers", scenario.centers.map(c => c.id === id ? {...c,...changes} : c));
  const remove = id => { update("centers", scenario.centers.filter(c => c.id !== id)); update("routes", scenario.routes.filter(r => r.centerId !== id)); };
  return <div className="content"><SectionIntro title="Centros de almacenamiento" desc="Registra los puntos desde los que se despacharán las ayudas y administra su inventario."/>
    <div className="panel form-panel"><h3>Registrar centro</h3><div className="form-row"><Field label="Nombre del centro"><input value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Ej. Centro Oriente"/></Field><Field label="Capacidad máxima de despacho"><input type="number" min="0" value={form.dispatchCapacity} onChange={e=>setForm({...form,dispatchCapacity:e.target.value})}/></Field><button className="btn btn-primary align-end" onClick={add}><Plus size={16}/> Agregar</button></div></div>
    <div className="panel"><TableHead title="Centros registrados" count={scenario.centers.length}/><div className="table-wrap"><table><thead><tr><th>Centro</th><th>Capacidad despacho</th>{scenario.aidTypes.map(a=><th key={a.id}>{a.name}</th>)}<th>Estado</th><th></th></tr></thead><tbody>{scenario.centers.map(c=><tr key={c.id}><td><b>{c.name}</b><small>{c.id}</small></td><td><input className="table-input" type="number" min="0" value={c.dispatchCapacity} onChange={e=>patch(c.id,{dispatchCapacity:Number(e.target.value)})}/></td>{scenario.aidTypes.map(a=><td key={a.id}><input className="table-input" type="number" min="0" value={c.inventory?.[a.id] ?? 0} onChange={e=>patch(c.id,{inventory:{...c.inventory,[a.id]:Number(e.target.value)}})}/></td>)}<td><button className={`toggle ${c.active ? "on" : ""}`} onClick={()=>patch(c.id,{active:!c.active})}>{c.active ? "Activo" : "Inactivo"}</button></td><td><button className="icon-btn danger" onClick={()=>remove(c.id)} title="Eliminar"><Trash2 size={16}/></button></td></tr>)}</tbody></table></div><p className="table-help">Edita directamente las cantidades de inventario. Las cantidades se expresan en la unidad definida para cada ayuda.</p></div>
  </div>;
}

function Aid({ scenario, update }) {
  const [form,setForm] = useState({name:"",unit:"unidades",indivisible:false});
  const add = () => {
    if (!form.name.trim() || !form.unit.trim()) return;
    const id = `A${Date.now()}`;
    update("aidTypes",[...scenario.aidTypes,{...form,id,name:form.name.trim(),unit:form.unit.trim()}]);
    update("centers",scenario.centers.map(c=>({...c,inventory:{...c.inventory,[id]:0}})));
    update("zones",scenario.zones.map(z=>({...z,demand:{...z.demand,[id]:0}})));
    setForm({name:"",unit:"unidades",indivisible:false});
  };
  const remove = id => {
    update("aidTypes",scenario.aidTypes.filter(a=>a.id!==id));
    update("centers",scenario.centers.map(c=>{const inventory={...c.inventory};delete inventory[id];return {...c,inventory};}));
    update("zones",scenario.zones.map(z=>{const demand={...z.demand};delete demand[id];return {...z,demand};}));
  };
  return <div className="content"><SectionIntro title="Tipos de ayuda humanitaria" desc="Los tipos de ayuda son parametrizables: puedes crear nuevos sin modificar el código fuente."/>
    <div className="panel form-panel"><h3>Nuevo tipo de ayuda</h3><div className="form-row"><Field label="Nombre"><input value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Ej. Kit de descanso"/></Field><Field label="Unidad de medida"><input value={form.unit} onChange={e=>setForm({...form,unit:e.target.value})} placeholder="Ej. kits, litros"/></Field><Field label="¿Es indivisible?"><select value={String(form.indivisible)} onChange={e=>setForm({...form,indivisible:e.target.value==="true"})}><option value="false">No, fraccionable</option><option value="true">Sí, entera</option></select></Field><button className="btn btn-primary align-end" onClick={add}><Plus size={16}/> Agregar</button></div></div>
    <div className="aid-grid">{scenario.aidTypes.map(a=><div className="aid-card" key={a.id}><div className="aid-icon"><Package size={21}/></div><div className="aid-card-body"><b>{a.name}</b><small>{a.unit} · {a.indivisible ? "Cantidad entera" : "Cantidad continua"}</small></div><button className="icon-btn danger" onClick={()=>remove(a.id)}><Trash2 size={16}/></button></div>)}</div>
  </div>;
}

function Zones({ scenario, update }) {
  const [form,setForm] = useState({name:"",population:0,priorityId:scenario.priorities[0]?.id || "",notes:""});
  const [priorityForm,setPriorityForm] = useState({name:"",weight:1});
  const addPriority = () => {
    if (!priorityForm.name.trim() || Number(priorityForm.weight) <= 0) return;
    update("priorities",[...scenario.priorities,{id:`P${Date.now()}`,name:priorityForm.name.trim(),weight:Number(priorityForm.weight)}]);
    setPriorityForm({name:"",weight:1});
  };
  const removePriority = id => {
    if (scenario.zones.some(z=>z.priorityId===id)) return;
    update("priorities",scenario.priorities.filter(p=>p.id!==id));
  };
  const patch = (id,changes) => update("zones",scenario.zones.map(z=>z.id===id?{...z,...changes}:z));
  const add = () => {
    if (!form.name.trim() || !form.priorityId || Number(form.population)<0) return;
    const demand=Object.fromEntries(scenario.aidTypes.map(a=>[a.id,0]));
    update("zones",[...scenario.zones,{...form,id:`Z${Date.now()}`,name:form.name.trim(),population:Number(form.population),demand}]);
    setForm({...form,name:"",population:0,notes:""});
  };
  const remove = id => { update("zones",scenario.zones.filter(z=>z.id!==id)); update("routes",scenario.routes.filter(r=>r.zoneId!==id)); };
  return <div className="content"><SectionIntro title="Zonas afectadas y demandas" desc="Registra la población, prioridad y necesidad de cada tipo de ayuda por zona."/>
    <div className="panel form-panel"><h3>Registrar zona afectada</h3><div className="form-row three"><Field label="Nombre de la zona"><input value={form.name} onChange={e=>setForm({...form,name:e.target.value})} placeholder="Ej. Vereda El Bosque"/></Field><Field label="Población afectada"><input type="number" min="0" value={form.population} onChange={e=>setForm({...form,population:e.target.value})}/></Field><Field label="Prioridad"><select value={form.priorityId} onChange={e=>setForm({...form,priorityId:e.target.value})}>{scenario.priorities.map(p=><option key={p.id} value={p.id}>{p.name} (peso {p.weight})</option>)}</select></Field></div><Field label="Observaciones o restricciones particulares"><input value={form.notes} onChange={e=>setForm({...form,notes:e.target.value})} placeholder="Información adicional (opcional)"/></Field><button className="btn btn-primary" onClick={add}><Plus size={16}/> Agregar zona</button></div>
    <div className="panel"><TableHead title="Zonas y demandas" count={scenario.zones.length}/><div className="table-wrap"><table><thead><tr><th>Zona</th><th>Población</th><th>Prioridad</th>{scenario.aidTypes.map(a=><th key={a.id}>Demanda: {a.name}</th>)}<th>Observaciones</th><th></th></tr></thead><tbody>{scenario.zones.map(z=><tr key={z.id}><td><b>{z.name}</b><small>{z.id}</small></td><td><input className="table-input" type="number" min="0" value={z.population} onChange={e=>patch(z.id,{population:Number(e.target.value)})}/></td><td><select className="table-select" value={z.priorityId} onChange={e=>patch(z.id,{priorityId:e.target.value})}>{scenario.priorities.map(p=><option key={p.id} value={p.id}>{p.name}</option>)}</select></td>{scenario.aidTypes.map(a=><td key={a.id}><input className="table-input" type="number" min="0" step={a.indivisible?1:"any"} value={z.demand?.[a.id]??0} onChange={e=>patch(z.id,{demand:{...z.demand,[a.id]:Number(e.target.value)}})}/></td>)}<td><input className="table-input wide" value={z.notes||""} onChange={e=>patch(z.id,{notes:e.target.value})}/></td><td><button className="icon-btn danger" onClick={()=>remove(z.id)}><Trash2 size={16}/></button></td></tr>)}</tbody></table></div><div className="subsection"><h4>Configuración de prioridades</h4><div className="form-row priority-form"><Field label="Nombre de prioridad"><input value={priorityForm.name} onChange={e=>setPriorityForm({...priorityForm,name:e.target.value})} placeholder="Ej. Muy alta"/></Field><Field label="Peso numérico"><input type="number" min="1" step="1" value={priorityForm.weight} onChange={e=>setPriorityForm({...priorityForm,weight:e.target.value})}/></Field><button className="btn btn-light align-end" onClick={addPriority}><Plus size={15}/> Agregar prioridad</button></div><div className="priority-list">{scenario.priorities.map(p=><div key={p.id}><span>{p.name}</span><input type="number" min="1" step="1" className="table-input priority-weight" value={p.weight} onChange={e=>update("priorities",scenario.priorities.map(x=>x.id===p.id?{...x,weight:Number(e.target.value)}:x))}/><small>peso</small><button className="icon-btn danger" title="Eliminar prioridad no asignada" disabled={scenario.zones.some(z=>z.priorityId===p.id)} onClick={()=>removePriority(p.id)}><Trash2 size={14}/></button></div>)}</div><p className="table-help">No se puede eliminar una prioridad que esté asignada a una zona.</p></div></div>
  </div>;
}

function Routes({ scenario, update }) {
  const [form,setForm]=useState({centerId:scenario.centers[0]?.id||"",zoneId:scenario.zones[0]?.id||"",cost:1000,capacity:50});
  const add=()=>{
    if(!form.centerId||!form.zoneId||Number(form.cost)<0||Number(form.capacity)<0)return;
    if(scenario.routes.some(r=>r.centerId===form.centerId && r.zoneId===form.zoneId))return;
    update("routes",[...scenario.routes,{...form,id:`R${Date.now()}`,cost:Number(form.cost),capacity:Number(form.capacity),available:true}]);
  };
  const patch=(id,changes)=>update("routes",scenario.routes.map(r=>r.id===id?{...r,...changes}:r));
  const remove=id=>update("routes",scenario.routes.filter(r=>r.id!==id));
  const centerName=id=>scenario.centers.find(c=>c.id===id)?.name||"Centro eliminado";
  const zoneName=id=>scenario.zones.find(z=>z.id===id)?.name||"Zona eliminada";
  return <div className="content"><SectionIntro title="Rutas de transporte" desc="Define las conexiones entre centros y zonas, sus costos y capacidades. Las rutas bloqueadas no podrán utilizarse."/>
    <div className="panel form-panel"><h3>Registrar ruta</h3><div className="form-row"><Field label="Centro de origen"><select value={form.centerId} onChange={e=>setForm({...form,centerId:e.target.value})}>{scenario.centers.map(c=><option key={c.id} value={c.id}>{c.name}</option>)}</select></Field><Field label="Zona de destino"><select value={form.zoneId} onChange={e=>setForm({...form,zoneId:e.target.value})}>{scenario.zones.map(z=><option key={z.id} value={z.id}>{z.name}</option>)}</select></Field><Field label="Costo proporcional (COP)"><input type="number" min="0" value={form.cost} onChange={e=>setForm({...form,cost:e.target.value})}/></Field><Field label="Capacidad máxima"><input type="number" min="0" value={form.capacity} onChange={e=>setForm({...form,capacity:e.target.value})}/></Field><button className="btn btn-primary align-end" onClick={add}><Plus size={16}/> Agregar</button></div></div>
    <div className="panel"><TableHead title="Rutas registradas" count={scenario.routes.length}/><div className="table-wrap"><table><thead><tr><th>Origen</th><th>Destino</th><th>Costo (COP)</th><th>Capacidad</th><th>Estado</th><th></th></tr></thead><tbody>{scenario.routes.map(r=><tr key={r.id}><td>{centerName(r.centerId)}</td><td>{zoneName(r.zoneId)}</td><td><input className="table-input" type="number" min="0" value={r.cost} onChange={e=>patch(r.id,{cost:Number(e.target.value)})}/></td><td><input className="table-input" type="number" min="0" value={r.capacity} onChange={e=>patch(r.id,{capacity:Number(e.target.value)})}/></td><td><button className={`toggle ${r.available?"on":"off"}`} onClick={()=>patch(r.id,{available:!r.available})}>{r.available?"Disponible":"Bloqueada"}</button></td><td><button className="icon-btn danger" onClick={()=>remove(r.id)}><Trash2 size={16}/></button></td></tr>)}</tbody></table></div></div>
  </div>;
}

function ScenarioPage({ scenario, errors, fileRef, exportFile, setScenario }) {
  return <div className="content"><SectionIntro title="Carga y administración de escenarios" desc="Importa escenarios en formato JSON, valida su estructura y exporta una copia para compartirla con el equipo."/>
    <div className="scenario-actions"><div className="panel upload-card"><div className="upload-icon"><Upload size={25}/></div><h3>Importar escenario</h3><p>Selecciona un archivo JSON con centros, ayudas, zonas, prioridades y rutas.</p><button className="btn btn-primary" onClick={()=>fileRef.current?.click()}><FileUp size={16}/> Seleccionar archivo</button></div><div className="panel upload-card"><div className="upload-icon"><Download size={25}/></div><h3>Exportar escenario</h3><p>Descarga la configuración actual para guardarla o compartirla.</p><button className="btn btn-light" onClick={exportFile}><Download size={16}/> Descargar JSON</button></div></div>
    <div className="panel"><div className="panel-heading"><div><h3>Instancia pequeña de prueba</h3><p>Escenario de demostración editable, basado en los rangos del enunciado.</p></div><span className="tag">2 centros · 4 zonas · 3 ayudas</span></div><div className="scenario-overview"><div><small>Centros</small><b>{scenario.centers.length}</b></div><div><small>Zonas</small><b>{scenario.zones.length}</b></div><div><small>Tipos de ayuda</small><b>{scenario.aidTypes.length}</b></div><div><small>Rutas</small><b>{scenario.routes.length}</b></div></div><button className="btn btn-light" onClick={()=>setScenario(clone(sampleScenario))}>Restaurar instancia de ejemplo</button><div className="subsection"><h4>Balance de oferta y demanda por ayuda</h4><div className="table-wrap"><table><thead><tr><th>Tipo de ayuda</th><th>Inventario total</th><th>Demanda total</th><th>Balance</th></tr></thead><tbody>{scenario.aidTypes.map(a=>{const stock=scenario.centers.filter(c=>c.active).reduce((sum,c)=>sum+Number(c.inventory?.[a.id]||0),0);const demand=scenario.zones.reduce((sum,z)=>sum+Number(z.demand?.[a.id]||0),0);return <tr key={a.id}><td><b>{a.name}</b><small>{a.unit}</small></td><td>{stock}</td><td>{demand}</td><td><span className={`tag ${stock>=demand?"tag-success":"tag-error"}`}>{stock>=demand?`Excedente ${stock-demand}`:`Déficit ${demand-stock}`}</span></td></tr>})}</tbody></table></div><p className="table-help">Este balance compara inventario disponible con demanda registrada; no reemplaza la optimización porque aún no considera capacidades de despacho ni rutas.</p></div></div>
    <div className="panel"><div className="panel-heading"><div><h3>Resultado de validación</h3><p>Se verifican relaciones, identificadores y cantidades no negativas.</p></div><span className={`tag ${errors.length?"tag-error":"tag-success"}`}>{errors.length?`${errors.length} errores`:"Sin errores"}</span></div>{errors.length?errors.map((e,i)=><div className="error-line" key={i}><CircleAlert size={14}/>{e}</div>):<div className="success-line"><ShieldCheck size={16}/> El escenario supera las validaciones del frontend.</div>}</div>
  </div>;
}

function SectionIntro({title,desc}) { return <div className="section-intro"><div><span className="eyebrow">GESTIÓN DE DATOS</span><h2>{title}</h2><p>{desc}</p></div></div>; }
function TableHead({title,count}) { return <div className="table-heading"><h3>{title}</h3><span className="count">{count} registros</span></div>; }
