import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { tokenizar, parsear, ejecutarMision } from "./aero_interpreter.js";

// --- Referencias de la interfaz HMI ---
const dom = {
  contenedor3D: document.getElementById("escena-3d"),
  estado: document.getElementById("estado-mision"),
  escenario: document.getElementById("select-escenario"),
  condicion: document.getElementById("select-condicion"),
  bateria: document.getElementById("range-bateria"),
  valBateria: document.getElementById("val-bateria"),
  velocidad: document.getElementById("range-velocidad"),
  valVelocidad: document.getElementById("val-velocidad"),
  btnEjecutar: document.getElementById("btn-ejecutar"),
  btnReiniciar: document.getElementById("btn-reiniciar"),
  btnRecargar: document.getElementById("btn-recargar-codigo"),
  editor: document.getElementById("editor-aero"),
  eventos: document.getElementById("lista-eventos"),
  telPos: document.getElementById("tel-pos"),
  telBat: document.getElementById("tel-bat"),
  telObs: document.getElementById("tel-obs"),
  telEst: document.getElementById("tel-est"),
  telMot: document.getElementById("tel-mot"),
  telExtra: document.getElementById("tel-extra"),
};

// --- Condiciones de prueba por escenario ---
const CONDICIONES = {
  A: [
    { id: "nominal", texto: "Nominal — Ruta despejada", bateria: 85 },
    { id: "obstaculo_evadible", texto: "Obstáculo en ruta (evadible +4m)", bateria: 85 },
    { id: "obstaculo_persistente", texto: "Obstáculo bloqueante persistente (RTL)", bateria: 85 },
    { id: "bateria_critica", texto: "Batería crítica en ruta (<18% RTL)", bateria: 24 },
  ],
  B: [
    { id: "nominal", texto: "Nominal — Entrega exitosa y siguiente punto", bateria: 85 },
    { id: "turbulencia", texto: "Turbulencia persistente (desvío a punto de espera)", bateria: 85 },
    { id: "ruta_bloqueada", texto: "Corredor bloqueado persistente (RTL)", bateria: 85 },
    { id: "perdida_energia", texto: "Pérdida de margen energético en vuelo (RTL)", bateria: 48 },
    { id: "prevuelo_fallido", texto: "Pre-vuelo fallido (batería <40%)", bateria: 30 },
  ],
};

const RUTAS_PROGRAMAS = {
  A: "../programas/escenario_a_patrulla.aero",
  B: "../programas/escenario_b_entrega.aero",
};

const codigosOriginales = { A: "", B: "" };
let controladorAbort = null;

// --- Escena Three.js ---
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0b1120);
scene.fog = new THREE.Fog(0x0b1120, 140, 420);

const camera = new THREE.PerspectiveCamera(50, 1, 0.5, 900);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
renderer.domElement.setAttribute("role", "img");
renderer.domElement.setAttribute("aria-label", "Entorno 3D de simulación de vuelo del dron AERO");
dom.contenedor3D.appendChild(renderer.domElement);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.maxPolarAngle = Math.PI / 2 - 0.04;

scene.add(new THREE.HemisphereLight(0xdbeafe, 0x1e293b, 0.95));
const dirLight = new THREE.DirectionalLight(0xffffff, 1.1);
dirLight.position.set(60, 110, 50);
scene.add(dirLight);

const grupoMapa = new THREE.Group();
scene.add(grupoMapa);

// --- Modelo 3D del cuadricóptero ---
const dronGrupo = new THREE.Group();
const cuerpo = new THREE.Mesh(
  new THREE.BoxGeometry(2.6, 0.85, 2.6),
  new THREE.MeshStandardMaterial({ color: 0x38bdf8, metalness: 0.35, roughness: 0.4 })
);
dronGrupo.add(cuerpo);

const matBrazo = new THREE.MeshStandardMaterial({ color: 0x64748b });
const matHelice = new THREE.MeshStandardMaterial({ color: 0xe2e8f0, transparent: true, opacity: 0.72 });
const helices = [];

for (const ang of [Math.PI / 4, (3 * Math.PI) / 4]) {
  const brazo = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.22, 0.32), matBrazo);
  brazo.rotation.y = ang;
  dronGrupo.add(brazo);
}

for (const [dx, dz] of [[-2.3, -2.3], [2.3, -2.3], [-2.3, 2.3], [2.3, 2.3]]) {
  const rotor = new THREE.Mesh(new THREE.CylinderGeometry(1.15, 1.15, 0.08, 16), matHelice);
  rotor.position.set(dx, 0.52, dz);
  dronGrupo.add(rotor);
  helices.push(rotor);
}

const matBaliza = new THREE.MeshStandardMaterial({
  color: 0x475569,
  emissive: 0x000000,
  emissiveIntensity: 1.8,
});
const balizaMesh = new THREE.Mesh(new THREE.SphereGeometry(0.42, 12, 12), matBaliza);
balizaMesh.position.set(0, 0.72, 0);
dronGrupo.add(balizaMesh);

// Carga útil (visible en Escenario B)
const cargaMesh = new THREE.Mesh(
  new THREE.BoxGeometry(1.4, 1.1, 1.4),
  new THREE.MeshStandardMaterial({ color: 0xf97316, roughness: 0.5 })
);
scene.add(cargaMesh);
scene.add(dronGrupo);

// Línea de trayectoria 3D
const puntosRuta = [];
const geoRuta = new THREE.BufferGeometry();
const matRuta = new THREE.LineBasicMaterial({ color: 0x38bdf8 });
const lineaRuta = new THREE.Line(geoRuta, matRuta);
lineaRuta.frustumCulled = false;
scene.add(lineaRuta);

// --- Estado físico simulado del dron ---
const sim = {
  x: 0,
  y: 0,
  z: 0,
  bateria: 85,
  voltaje: 15.6,
  temperatura: 34,
  motoresArmados: false,
  balizaActiva: false,
  cargaEnBodega: true,
  cargaSueltaPos: null,
  turbulenciaVisual: false,
  enEjecucion: false,
};

const aeroAThree = (x, y, z) => new THREE.Vector3(x, z, y);

function actualizarPosicion3D() {
  dronGrupo.position.copy(aeroAThree(sim.x, sim.y, sim.z + 0.6));
  if (sim.cargaEnBodega) {
    cargaMesh.position.set(sim.x, sim.z - 0.15, sim.y);
  }
}

function registrarPuntoRuta() {
  puntosRuta.push(aeroAThree(sim.x, sim.y, sim.z + 0.6));
  geoRuta.setFromPoints(puntosRuta);
  geoRuta.computeBoundingSphere();
}

function limpiarGrupo(grupo) {
  while (grupo.children.length > 0) {
    const hijo = grupo.children.pop();
    hijo.geometry?.dispose();
    if (Array.isArray(hijo.material)) hijo.material.forEach((m) => m.dispose());
    else hijo.material?.dispose();
  }
}

function crearMarcador(x, y, color, alturaPoste = 0.25, radio = 2.6) {
  const aro = new THREE.Mesh(
    new THREE.CylinderGeometry(radio, radio, 0.25, 24),
    new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.78 })
  );
  aro.position.set(x, 0.12, y);
  grupoMapa.add(aro);

  if (alturaPoste > 0.5) {
    const poste = new THREE.Mesh(
      new THREE.CylinderGeometry(0.18, 0.18, alturaPoste, 8),
      new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.35 })
    );
    poste.position.set(x, alturaPoste / 2, y);
    grupoMapa.add(poste);
  }
}

function construirMapa() {
  limpiarGrupo(grupoMapa);
  const esc = dom.escenario.value;
  const cond = dom.condicion.value;

  const tamGrilla = esc === "A" ? 120 : 280;
  const grid = new THREE.GridHelper(tamGrilla, tamGrilla / 10, 0x334155, 0x1e293b);
  grid.position.set(esc === "A" ? 25 : 90, 0, esc === "A" ? 25 : 50);
  grupoMapa.add(grid);

  // Base de lanzamiento (0, 0)
  crearMarcador(0, 0, 0x38bdf8, 0.25, 3.8);

  if (esc === "A") {
    for (const [wx, wy] of [[50, 0], [50, 50], [0, 50]]) {
      crearMarcador(wx, wy, 0x22c55e, 15, 2.2);
    }
    const guia = new THREE.Line(
      new THREE.BufferGeometry().setFromPoints([
        aeroAThree(0, 0, 15), aeroAThree(50, 0, 15),
        aeroAThree(50, 50, 15), aeroAThree(0, 50, 15), aeroAThree(0, 0, 15),
      ]),
      new THREE.LineDashedMaterial({ color: 0x475569, dashSize: 2, gapSize: 1.5 })
    );
    guia.computeLineDistances();
    grupoMapa.add(guia);

    if (cond === "obstaculo_evadible" || cond === "obstaculo_persistente") {
      const alto = cond === "obstaculo_evadible" ? 17 : 42;
      const obs = new THREE.Mesh(
        new THREE.BoxGeometry(7, alto, 7),
        new THREE.MeshStandardMaterial({ color: 0xef4444, transparent: true, opacity: 0.65 })
      );
      obs.position.set(50, alto / 2, 25);
      grupoMapa.add(obs);
    }

    camera.position.set(-28, 48, 86);
    controls.target.set(25, 8, 25);
  } else {
    crearMarcador(120, 85, 0x22c55e, 18, 3.6); // Objetivo de entrega
    crearMarcador(60, 40, 0x60a5fa, 18, 3.2);  // Punto de espera seguro
    crearMarcador(180, 95, 0xf59e0b, 18, 3.2); // Siguiente punto de control

    if (cond === "ruta_bloqueada") {
      const muro = new THREE.Mesh(
        new THREE.BoxGeometry(6, 34, 22),
        new THREE.MeshStandardMaterial({ color: 0xef4444, transparent: true, opacity: 0.65 })
      );
      muro.position.set(127, 17, 90);
      muro.rotation.y = -Math.atan2(85, 120);
      grupoMapa.add(muro);
    } else if (cond === "turbulencia") {
      const zona = new THREE.Mesh(
        new THREE.CylinderGeometry(28, 28, 26, 24, 1, true),
        new THREE.MeshStandardMaterial({ color: 0xf59e0b, transparent: true, opacity: 0.22, side: THREE.DoubleSide })
      );
      zona.position.set(120, 13, 85);
      grupoMapa.add(zona);
    }

    camera.position.set(-35, 85, 190);
    controls.target.set(90, 10, 50);
  }

  cargaMesh.visible = esc === "B";
  controls.update();
}

// --- Telemetría y Bitácora ---
function calcularSensores() {
  const esc = dom.escenario.value;
  const cond = dom.condicion.value;
  let distanciaObs = 15.0;
  let estable = true;

  if (esc === "A") {
    const enTramoObstaculo = sim.x >= 45 && sim.y < 15 && sim.z > 1;
    if (cond === "obstaculo_evadible" && enTramoObstaculo && sim.z < 18) {
      distanciaObs = 2.2;
    } else if (cond === "obstaculo_persistente" && enTramoObstaculo) {
      distanciaObs = 1.8;
    }
  } else {
    if (cond === "ruta_bloqueada" && sim.z > 1 && sim.x >= 100) {
      distanciaObs = 2.0;
    } else if (cond === "turbulencia" && sim.z > 1) {
      estable = false;
    }
  }
  return { distanciaObs, estable };
}

function actualizarTelemetria() {
  const { distanciaObs, estable } = calcularSensores();
  dom.telPos.textContent = `${sim.x.toFixed(1)}m, ${sim.y.toFixed(1)}m, ${sim.z.toFixed(1)}m`;
  dom.telBat.textContent = `${sim.bateria.toFixed(0)}% · ${sim.voltaje.toFixed(1)}V · ${sim.temperatura.toFixed(0)}°C`;
  dom.telObs.textContent = `${distanciaObs.toFixed(1)}m`;
  dom.telEst.textContent = estable ? "Estable" : "Inestable";
  dom.telMot.textContent = sim.motoresArmados ? "Armados" : "Desarmados";
  const cargaTxt = dom.escenario.value === "B" ? (sim.cargaEnBodega ? "En bodega" : "Liberada") : "N/A";
  dom.telExtra.textContent = `${cargaTxt} · ${sim.balizaActiva ? "Baliza ON" : "Baliza OFF"}`;
}

function setEstado(texto, clase = "") {
  dom.estado.textContent = texto;
  dom.estado.className = `topbar-status ${clase}`.trim();
}

function agregarEvento(mensaje, tipo = "") {
  const li = document.createElement("li");
  if (tipo) li.className = tipo;
  const hora = new Date().toLocaleTimeString("es-ES", { hour12: false });
  li.textContent = `[${hora}] ${mensaje}`;
  dom.eventos.prepend(li);
}

// --- Animación fluida de primitivas de vuelo ---
function esperarMs(ms, signal) {
  return new Promise((resolve, reject) => {
    if (signal.aborted) return reject(new DOMException("Detenido", "AbortError"));
    const id = setTimeout(resolve, ms / Number(dom.velocidad.value));
    signal.addEventListener("abort", () => {
      clearTimeout(id);
      reject(new DOMException("Detenido", "AbortError"));
    }, { once: true });
  });
}

function moverSuave(destX, destY, destZ, signal) {
  const inicio = { x: sim.x, y: sim.y, z: sim.z };
  const dist = Math.hypot(destX - inicio.x, destY - inicio.y, destZ - inicio.z);
  const duracionBase = Math.max(450, Math.min(2600, dist * 24));
  const cond = dom.condicion.value;
  const tasaDrenaje = cond === "bateria_critica" ? 0.16 : cond === "perdida_energia" ? 1.35 : 0.08;

  return new Promise((resolve, reject) => {
    const t0 = performance.now();
    const batInicial = sim.bateria;
    const drainTotal = Math.max(1.5, dist * tasaDrenaje);

    function paso(ahora) {
      if (signal.aborted) return reject(new DOMException("Detenido", "AbortError"));
      const duracion = duracionBase / Number(dom.velocidad.value);
      const t = Math.min(1, (ahora - t0) / duracion);
      const k = t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;

      sim.x = inicio.x + (destX - inicio.x) * k;
      sim.y = inicio.y + (destY - inicio.y) * k;
      sim.z = inicio.z + (destZ - inicio.z) * k;
      sim.bateria = Math.max(4, batInicial - drainTotal * t);
      sim.voltaje = 13.2 + (sim.bateria / 100) * 3.0;
      sim.temperatura = cond === "perdida_energia" ? 36 + t * 24 : 33 + (100 - sim.bateria) * 0.12;

      actualizarPosicion3D();
      registrarPuntoRuta();
      actualizarTelemetria();

      if (t < 1) requestAnimationFrame(paso);
      else resolve();
    }
    requestAnimationFrame(paso);
  });
}

function crearPuenteHardware(signal) {
  return {
    armar_motores: async () => {
      sim.motoresArmados = true;
      actualizarTelemetria();
      await esperarMs(350, signal);
    },
    desarmar_motores: async () => {
      sim.motoresArmados = false;
      actualizarTelemetria();
      await esperarMs(250, signal);
    },
    despegar: async (altitud) => {
      await moverSuave(sim.x, sim.y, altitud, signal);
    },
    mover_a: async (x, y, z) => {
      await moverSuave(x, y, z, signal);
    },
    estabilizar: async () => {
      sim.turbulenciaVisual = !calcularSensores().estable;
      await esperarMs(550, signal);
      sim.turbulenciaVisual = false;
    },
    activar_retorno_base: async () => {
      matRuta.color.setHex(sim.balizaActiva ? 0xf59e0b : 0x38bdf8);
      await moverSuave(0, 0, Math.max(sim.z, 12), signal);
    },
    aterrizar_seguro: async () => {
      await moverSuave(sim.x, sim.y, 0, signal);
    },
    liberar_carga: async () => {
      sim.cargaEnBodega = false;
      sim.cargaSueltaPos = { x: sim.x, y: sim.z, z: sim.y };
      actualizarTelemetria();
      await esperarMs(650, signal);
    },
    activar_baliza: async () => {
      sim.balizaActiva = true;
      matRuta.color.setHex(0xef4444);
      actualizarTelemetria();
      await esperarMs(200, signal);
    },
    registrar_evento: async (msg) => {
      const upper = String(msg).toUpperCase();
      const clase =
        upper.includes("ALERTA") || upper.includes("EMERGENCIA") || upper.includes("ABORT") || upper.includes("FALLIDO")
          ? "ev-alerta"
          : upper.includes("COMPLETADA") || upper.includes("LIBERADA") || upper.includes("DESARMADOS")
            ? "ev-ok"
            : "";
      agregarEvento(msg, clase);
    },
    leer_altitud: () => sim.z,
    es_estable: () => calcularSensores().estable,
    leer_bateria: () => sim.bateria,
    leer_voltaje: () => sim.voltaje,
    leer_temperatura_bateria: () => sim.temperatura,
    distancia_obstaculo: () => calcularSensores().distanciaObs,
  };
}

// --- Control de ciclo de vida ---
function reiniciarEscena() {
  if (controladorAbort) {
    controladorAbort.abort();
    controladorAbort = null;
  }
  sim.enEjecucion = false;
  sim.x = 0;
  sim.y = 0;
  sim.z = 0;
  sim.bateria = Number(dom.bateria.value);
  sim.voltaje = 13.2 + (sim.bateria / 100) * 3.0;
  sim.temperatura = 34;
  sim.motoresArmados = false;
  sim.balizaActiva = false;
  sim.cargaEnBodega = true;
  sim.cargaSueltaPos = null;
  sim.turbulenciaVisual = false;

  puntosRuta.length = 0;
  geoRuta.setFromPoints([]);
  matRuta.color.setHex(0x38bdf8);
  matBaliza.color.setHex(0x475569);
  matBaliza.emissive.setHex(0x000000);

  dom.eventos.innerHTML = "";
  construirMapa();
  actualizarPosicion3D();
  registrarPuntoRuta();
  actualizarTelemetria();
  setEstado("Listo para despegar");
}

function poblarCondiciones() {
  const esc = dom.escenario.value;
  dom.condicion.innerHTML = "";
  for (const item of CONDICIONES[esc]) {
    const opt = document.createElement("option");
    opt.value = item.id;
    opt.textContent = item.texto;
    dom.condicion.appendChild(opt);
  }
  aplicarBateriaPreset();
}

function aplicarBateriaPreset() {
  const esc = dom.escenario.value;
  const preset = CONDICIONES[esc].find((c) => c.id === dom.condicion.value);
  if (preset) {
    dom.bateria.value = String(preset.bateria);
    dom.valBateria.textContent = `${preset.bateria}%`;
  }
}

async function cargarCodigoEscenario(esc) {
  if (!codigosOriginales[esc]) {
    const resp = await fetch(RUTAS_PROGRAMAS[esc]);
    if (!resp.ok) throw new Error(`No se pudo cargar ${RUTAS_PROGRAMAS[esc]}`);
    codigosOriginales[esc] = await resp.text();
  }
  dom.editor.value = codigosOriginales[esc];
}

async function ejecutar() {
  reiniciarEscena();
  controladorAbort = new AbortController();
  const { signal } = controladorAbort;
  sim.enEjecucion = true;

  try {
    const tokens = tokenizar(dom.editor.value);
    const ast = parsear(tokens);
    setEstado(`Ejecutando ${ast.nombre}...`, "is-running");
    await ejecutarMision(ast, crearPuenteHardware(signal), signal);
    setEstado(`Misión '${ast.nombre}' finalizada`, sim.balizaActiva ? "is-alert" : "is-ok");
  } catch (err) {
    if (err.name === "AbortError") return;
    agregarEvento(err.message, "ev-alerta");
    setEstado("Error en código AERO", "is-alert");
  } finally {
    sim.enEjecucion = false;
  }
}

// --- Bucle de renderizado 3D ---
function animar(tiempo) {
  requestAnimationFrame(animar);
  if (sim.motoresArmados) {
    for (const h of helices) h.rotation.y += 0.45;
  }
  if (sim.balizaActiva) {
    const pulso = Math.sin(tiempo * 0.014) > 0;
    matBaliza.color.setHex(pulso ? 0xef4444 : 0x7f1d1d);
    matBaliza.emissive.setHex(pulso ? 0xef4444 : 0x000000);
  }
  if (sim.turbulenciaVisual) {
    dronGrupo.rotation.z = Math.sin(tiempo * 0.025) * 0.22;
    dronGrupo.rotation.x = Math.cos(tiempo * 0.02) * 0.16;
  } else {
    dronGrupo.rotation.z *= 0.85;
    dronGrupo.rotation.x *= 0.85;
  }
  if (sim.cargaSueltaPos && cargaMesh.position.y > 0.6) {
    cargaMesh.position.y = Math.max(0.6, cargaMesh.position.y - 0.35);
  }
  controls.update();
  renderer.render(scene, camera);
}

function ajustarTamano() {
  const { clientWidth: w, clientHeight: h } = dom.contenedor3D;
  camera.aspect = w / Math.max(1, h);
  camera.updateProjectionMatrix();
  renderer.setSize(w, h);
}

// --- Eventos de usuario ---
dom.escenario.addEventListener("change", async () => {
  poblarCondiciones();
  await cargarCodigoEscenario(dom.escenario.value);
  reiniciarEscena();
});
dom.condicion.addEventListener("change", () => {
  aplicarBateriaPreset();
  reiniciarEscena();
});
dom.bateria.addEventListener("input", () => {
  dom.valBateria.textContent = `${dom.bateria.value}%`;
  if (!sim.enEjecucion) reiniciarEscena();
});
dom.velocidad.addEventListener("input", () => {
  dom.valVelocidad.textContent = `${dom.velocidad.value}x`;
});
dom.btnEjecutar.addEventListener("click", ejecutar);
dom.btnReiniciar.addEventListener("click", reiniciarEscena);
dom.btnRecargar.addEventListener("click", () => {
  dom.editor.value = codigosOriginales[dom.escenario.value] || "";
});
window.addEventListener("resize", ajustarTamano);

// --- Arranque inicial ---
poblarCondiciones();
ajustarTamano();
cargarCodigoEscenario("A")
  .then(() => {
    reiniciarEscena();
    requestAnimationFrame(animar);
  })
  .catch((err) => {
    agregarEvento(`${err.message}. Abre la carpeta 'Actividad 3' con 'python -m http.server'.`, "ev-alerta");
    setEstado("Inicia servidor local HTTP", "is-alert");
    requestAnimationFrame(animar);
  });
