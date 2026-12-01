export const sampleScenario = {
  scenarioName: "Instancia pequeña - Emergencia regional",
  currency: "COP",
  aidTypes: [
    { id: "A1", name: "Agua", unit: "litros", indivisible: false },
    { id: "A2", name: "Kit de mercado", unit: "kits", indivisible: true },
    { id: "A3", name: "Kit de aseo", unit: "kits", indivisible: true }
  ],
  priorities: [
    { id: "P1", name: "Crítica", weight: 4 },
    { id: "P2", name: "Alta", weight: 3 },
    { id: "P3", name: "Media", weight: 2 },
    { id: "P4", name: "Baja", weight: 1 }
  ],
  centers: [
    {
      id: "C1", name: "Centro Norte", active: true, dispatchCapacity: 150,
      inventory: { A1: 100, A2: 35, A3: 25 }
    },
    {
      id: "C2", name: "Centro Sur", active: true, dispatchCapacity: 130,
      inventory: { A1: 80, A2: 25, A3: 30 }
    }
  ],
  zones: [
    {
      id: "Z1", name: "Zona A - Ribera", population: 420, priorityId: "P1",
      demand: { A1: 120, A2: 45, A3: 25 }, notes: "Acceso limitado"
    },
    {
      id: "Z2", name: "Zona B - Centro poblado", population: 310, priorityId: "P2",
      demand: { A1: 90, A2: 30, A3: 20 }, notes: ""
    },
    {
      id: "Z3", name: "Zona C - Vereda", population: 180, priorityId: "P3",
      demand: { A1: 70, A2: 20, A3: 15 }, notes: ""
    },
    {
      id: "Z4", name: "Zona D - Periferia", population: 95, priorityId: "P4",
      demand: { A1: 45, A2: 12, A3: 10 }, notes: "Vía secundaria"
    }
  ],
  routes: [
    { id: "R1", centerId: "C1", zoneId: "Z1", available: true, cost: 1200, capacity: 90 },
    { id: "R2", centerId: "C1", zoneId: "Z2", available: true, cost: 900, capacity: 100 },
    { id: "R3", centerId: "C1", zoneId: "Z3", available: false, cost: 1500, capacity: 0 },
    { id: "R4", centerId: "C1", zoneId: "Z4", available: true, cost: 1800, capacity: 50 },
    { id: "R5", centerId: "C2", zoneId: "Z1", available: true, cost: 1600, capacity: 70 },
    { id: "R6", centerId: "C2", zoneId: "Z2", available: true, cost: 800, capacity: 80 },
    { id: "R7", centerId: "C2", zoneId: "Z3", available: true, cost: 1000, capacity: 85 },
    { id: "R8", centerId: "C2", zoneId: "Z4", available: true, cost: 1100, capacity: 45 }
  ]
};
