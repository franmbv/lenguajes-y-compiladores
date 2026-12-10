const PALABRAS_CLAVE = new Set([
  "mision", "fin_mision", "var", "const",
  "si", "entonces", "sino_si", "sino", "fin_si",
  "mientras", "hacer", "fin_mientras",
  "repetir_hasta", "fin_repetir",
]);

const OPERADORES_LOGICOS = new Set(["y", "o", "no"]);
const LITERALES_BOOLEANOS = new Set(["verdadero", "falso"]);

export const PRIMITIVAS_ACCION = {
  armar_motores: 0,
  desarmar_motores: 0,
  despegar: 1,
  mover_a: 3,
  estabilizar: 0,
  activar_retorno_base: 0,
  aterrizar_seguro: 0,
  liberar_carga: 0,
  activar_baliza: 0,
  registrar_evento: 1,
};

export const PRIMITIVAS_SENSOR = {
  leer_altitud: 0,
  es_estable: 0,
  leer_bateria: 0,
  leer_voltaje: 0,
  leer_temperatura_bateria: 0,
  distancia_obstaculo: 0,
};

const PATRON_LEXICO = new RegExp(
  [
    "(?<ESPACIO>[ \\t\\r\\n]+)",
    "(?<COMENTARIO>//[^\\n]*)",
    "(?<LIT_MAGNITUD>[0-9]+(?:\\.[0-9]+)?(?:m|%|s|V|C)(?![a-zA-Z0-9_]))",
    "(?<LIT_REAL>[0-9]+\\.[0-9]+(?![a-zA-Z_]))",
    "(?<LIT_ENTERO>[0-9]+(?![a-zA-Z_.]))",
    '(?<LIT_CADENA>"(?:[^"\\\\\\n]|\\\\.)*")',
    "(?<PALABRA>[a-zA-Z_][a-zA-Z0-9_]*)",
    "(?<OP_RELACIONAL>==|!=|<=|>=|<|>)",
    "(?<OP_ASIGNACION>=)",
    "(?<OP_ARITMETICO>[+\\-*/])",
    "(?<DELIMITADOR>[(),;])",
  ].join("|"),
  "y"
);

function clasificarPalabra(lexema) {
  if (LITERALES_BOOLEANOS.has(lexema)) return "LIT_BOOLEANO";
  if (PALABRAS_CLAVE.has(lexema)) return "PALABRA_CLAVE";
  if (OPERADORES_LOGICOS.has(lexema)) return "OPERADOR_LOGICO";
  if (Object.hasOwn(PRIMITIVAS_ACCION, lexema)) return "PRIMITIVA_ACCION";
  if (Object.hasOwn(PRIMITIVAS_SENSOR, lexema)) return "PRIMITIVA_SENSOR";
  return "IDENTIFICADOR";
}

export function tokenizar(codigo) {
  const tokens = [];
  let pos = 0;
  let linea = 1;
  let inicioLinea = 0;

  while (pos < codigo.length) {
    PATRON_LEXICO.lastIndex = pos;
    const match = PATRON_LEXICO.exec(codigo);
    if (!match) {
      const col = pos - inicioLinea + 1;
      const muestra = codigo.slice(pos, pos + 20).split("\n")[0];
      throw new Error(`Error lexico en linea ${linea}, columna ${col}: token invalido cerca de '${muestra}'.`);
    }

    const lexema = match[0];
    const col = pos - inicioLinea + 1;
    const tipoCrudo = Object.keys(match.groups).find((k) => match.groups[k] !== undefined);

    if (tipoCrudo === "ESPACIO") {
      const saltos = lexema.split("\n").length - 1;
      if (saltos > 0) {
        linea += saltos;
        inicioLinea = pos + lexema.lastIndexOf("\n") + 1;
      }
    } else if (tipoCrudo !== "COMENTARIO") {
      const tipo = tipoCrudo === "PALABRA" ? clasificarPalabra(lexema) : tipoCrudo;
      tokens.push({ tipo, valor: lexema, linea, col });
    }
    pos = PATRON_LEXICO.lastIndex;
  }

  tokens.push({ tipo: "EOF", valor: "<EOF>", linea, col: codigo.length - inicioLinea + 1 });
  return tokens;
}

export function parsear(tokens) {
  let i = 0;
  const actual = () => tokens[i];
  const avanzar = () => tokens[i++];
  const coincide = (tipo, valor = null) =>
    actual().tipo === tipo && (valor === null || actual().valor === valor);

  function esperar(tipo, valor = null) {
    const tok = actual();
    if (!coincide(tipo, valor)) {
      const esp = valor !== null ? `'${valor}'` : tipo;
      const enc = tok.tipo === "EOF" ? "fin de archivo" : `'${tok.valor}'`;
      throw new Error(`Error sintactico en linea ${tok.linea}, columna ${tok.col}: se esperaba ${esp} y se encontro ${enc}.`);
    }
    return avanzar();
  }

  function programa() {
    esperar("PALABRA_CLAVE", "mision");
    const nombre = esperar("IDENTIFICADOR").valor;
    const sentencias = listaSentencias(new Set(["fin_mision"]));
    esperar("PALABRA_CLAVE", "fin_mision");
    if (actual().tipo !== "EOF") {
      throw new Error(`Error sintactico en linea ${actual().linea}: contenido inesperado tras 'fin_mision'.`);
    }
    return { tipo: "Mision", nombre, sentencias };
  }

  function listaSentencias(terminadores) {
    const lista = [];
    while (actual().tipo !== "EOF" && !(actual().tipo === "PALABRA_CLAVE" && terminadores.has(actual().valor))) {
      lista.push(sentencia());
    }
    return lista;
  }

  function sentencia() {
    const tok = actual();
    if (tok.tipo === "PALABRA_CLAVE") {
      if (tok.valor === "var" || tok.valor === "const") {
        const esConst = avanzar().valor === "const";
        const nombre = esperar("IDENTIFICADOR").valor;
        esperar("OP_ASIGNACION", "=");
        const expr = expresion();
        esperar("DELIMITADOR", ";");
        return { tipo: "Declaracion", esConst, nombre, expr, linea: tok.linea };
      }
      if (tok.valor === "si") return sentCondicional();
      if (tok.valor === "mientras") {
        avanzar();
        const cond = expresion();
        esperar("PALABRA_CLAVE", "hacer");
        const cuerpo = listaSentencias(new Set(["fin_mientras"]));
        esperar("PALABRA_CLAVE", "fin_mientras");
        return { tipo: "Mientras", cond, cuerpo, linea: tok.linea };
      }
      if (tok.valor === "repetir_hasta") {
        avanzar();
        const cond = expresion();
        esperar("PALABRA_CLAVE", "hacer");
        const cuerpo = listaSentencias(new Set(["fin_repetir"]));
        esperar("PALABRA_CLAVE", "fin_repetir");
        return { tipo: "RepetirHasta", cond, cuerpo, linea: tok.linea };
      }
      throw new Error(`Error sintactico en linea ${tok.linea}: palabra clave inesperada '${tok.valor}'.`);
    }

    if (tok.tipo === "IDENTIFICADOR") {
      const nombre = avanzar().valor;
      esperar("OP_ASIGNACION", "=");
      const expr = expresion();
      esperar("DELIMITADOR", ";");
      return { tipo: "Asignacion", nombre, expr, linea: tok.linea };
    }

    if (tok.tipo === "PRIMITIVA_ACCION") {
      const nombre = avanzar().valor;
      const args = leerArgs();
      const aridad = PRIMITIVAS_ACCION[nombre];
      if (args.length !== aridad) {
        throw new Error(`Error sintactico en linea ${tok.linea}: '${nombre}' requiere ${aridad} argumento(s), recibio ${args.length}.`);
      }
      esperar("DELIMITADOR", ";");
      return { tipo: "Accion", nombre, args, linea: tok.linea };
    }

    throw new Error(`Error sintactico en linea ${tok.linea}: sentencia invalida cerca de '${tok.valor}'.`);
  }

  function sentCondicional() {
    const linea = esperar("PALABRA_CLAVE", "si").linea;
    const cierre = new Set(["sino_si", "sino", "fin_si"]);
    const ramas = [{ cond: expresion(), cuerpo: (esperar("PALABRA_CLAVE", "entonces"), listaSentencias(cierre)) }];

    while (coincide("PALABRA_CLAVE", "sino_si")) {
      avanzar();
      const cond = expresion();
      esperar("PALABRA_CLAVE", "entonces");
      ramas.push({ cond, cuerpo: listaSentencias(cierre) });
    }

    let sino = null;
    if (coincide("PALABRA_CLAVE", "sino")) {
      avanzar();
      sino = listaSentencias(new Set(["fin_si"]));
    }
    esperar("PALABRA_CLAVE", "fin_si");
    return { tipo: "Si", ramas, sino, linea };
  }

  function leerArgs() {
    esperar("DELIMITADOR", "(");
    const args = [];
    if (!coincide("DELIMITADOR", ")")) {
      args.push(expresion());
      while (coincide("DELIMITADOR", ",")) {
        avanzar();
        args.push(expresion());
      }
    }
    esperar("DELIMITADOR", ")");
    return args;
  }

  const expresion = () => exprO();

  function exprO() {
    let izq = exprY();
    while (coincide("OPERADOR_LOGICO", "o")) {
      avanzar();
      izq = { tipo: "Binario", op: "o", izq, der: exprY() };
    }
    return izq;
  }

  function exprY() {
    let izq = exprNo();
    while (coincide("OPERADOR_LOGICO", "y")) {
      avanzar();
      izq = { tipo: "Binario", op: "y", izq, der: exprNo() };
    }
    return izq;
  }

  function exprNo() {
    if (coincide("OPERADOR_LOGICO", "no")) {
      avanzar();
      return { tipo: "Unario", op: "no", expr: exprNo() };
    }
    return exprRelacional();
  }

  function exprRelacional() {
    const izq = exprAditiva();
    if (actual().tipo === "OP_RELACIONAL") {
      const op = avanzar().valor;
      return { tipo: "Binario", op, izq, der: exprAditiva() };
    }
    return izq;
  }

  function exprAditiva() {
    let izq = exprMult();
    while (actual().tipo === "OP_ARITMETICO" && (actual().valor === "+" || actual().valor === "-")) {
      const op = avanzar().valor;
      izq = { tipo: "Binario", op, izq, der: exprMult() };
    }
    return izq;
  }

  function exprMult() {
    let izq = exprUnaria();
    while (actual().tipo === "OP_ARITMETICO" && (actual().valor === "*" || actual().valor === "/")) {
      const op = avanzar().valor;
      izq = { tipo: "Binario", op, izq, der: exprUnaria() };
    }
    return izq;
  }

  function exprUnaria() {
    if (coincide("OP_ARITMETICO", "-")) {
      avanzar();
      return { tipo: "Unario", op: "-", expr: exprUnaria() };
    }
    return primario();
  }

  function primario() {
    const tok = actual();
    if (tok.tipo === "LIT_MAGNITUD") {
      avanzar();
      return { tipo: "Literal", valor: parseFloat(tok.valor) };
    }
    if (tok.tipo === "LIT_REAL" || tok.tipo === "LIT_ENTERO") {
      avanzar();
      return { tipo: "Literal", valor: Number(tok.valor) };
    }
    if (tok.tipo === "LIT_CADENA") {
      avanzar();
      return { tipo: "Literal", valor: tok.valor.slice(1, -1) };
    }
    if (tok.tipo === "LIT_BOOLEANO") {
      avanzar();
      return { tipo: "Literal", valor: tok.valor === "verdadero" };
    }
    if (tok.tipo === "IDENTIFICADOR") {
      avanzar();
      return { tipo: "Variable", nombre: tok.valor, linea: tok.linea };
    }
    if (tok.tipo === "PRIMITIVA_SENSOR") {
      const nombre = avanzar().valor;
      const args = leerArgs();
      const aridad = PRIMITIVAS_SENSOR[nombre];
      if (args.length !== aridad) {
        throw new Error(`Error sintactico en linea ${tok.linea}: '${nombre}' requiere ${aridad} argumento(s).`);
      }
      return { tipo: "Sensor", nombre, args, linea: tok.linea };
    }
    if (coincide("DELIMITADOR", "(")) {
      avanzar();
      const expr = expresion();
      esperar("DELIMITADOR", ")");
      return expr;
    }
    if (tok.tipo === "PRIMITIVA_ACCION") {
      throw new Error(`Error sintactico en linea ${tok.linea}: la accion '${tok.valor}' no puede usarse dentro de una expresion.`);
    }
    throw new Error(`Error sintactico en linea ${tok.linea}: expresion invalida cerca de '${tok.valor}'.`);
  }

  return programa();
}

export async function ejecutarMision(ast, hardware, signal) {
  const entorno = new Map();
  const constantes = new Set();
  const MAX_ITERACIONES = 200;

  function verificarAbortado() {
    if (signal?.aborted) throw new DOMException("Mision detenida.", "AbortError");
  }

  function evaluar(nodo) {
    verificarAbortado();
    switch (nodo.tipo) {
      case "Literal":
        return nodo.valor;
      case "Variable":
        if (!entorno.has(nodo.nombre)) {
          throw new Error(`Variable no declarada '${nodo.nombre}' en linea ${nodo.linea}.`);
        }
        return entorno.get(nodo.nombre);
      case "Sensor":
        return hardware[nodo.nombre]();
      case "Unario": {
        const val = evaluar(nodo.expr);
        return nodo.op === "no" ? !val : -val;
      }
      case "Binario": {
        if (nodo.op === "y") return Boolean(evaluar(nodo.izq)) && Boolean(evaluar(nodo.der));
        if (nodo.op === "o") return Boolean(evaluar(nodo.izq)) || Boolean(evaluar(nodo.der));
        const a = evaluar(nodo.izq);
        const b = evaluar(nodo.der);
        switch (nodo.op) {
          case "+": return a + b;
          case "-": return a - b;
          case "*": return a * b;
          case "/": return a / b;
          case "==": return a === b;
          case "!=": return a !== b;
          case "<": return a < b;
          case "<=": return a <= b;
          case ">": return a > b;
          case ">=": return a >= b;
        }
      }
    }
    throw new Error(`Nodo de expresion desconocido: ${nodo.tipo}`);
  }

  async function ejecutarBloque(sentencias) {
    for (const s of sentencias) {
      verificarAbortado();
      if (s.tipo === "Declaracion") {
        entorno.set(s.nombre, evaluar(s.expr));
        if (s.esConst) constantes.add(s.nombre);
      } else if (s.tipo === "Asignacion") {
        if (constantes.has(s.nombre)) {
          throw new Error(`No se puede reasignar la constante '${s.nombre}' en linea ${s.linea}.`);
        }
        entorno.set(s.nombre, evaluar(s.expr));
      } else if (s.tipo === "Accion") {
        const vals = s.args.map(evaluar);
        await hardware[s.nombre](...vals);
      } else if (s.tipo === "Si") {
        let ejecutado = false;
        for (const rama of s.ramas) {
          if (evaluar(rama.cond)) {
            await ejecutarBloque(rama.cuerpo);
            ejecutado = true;
            break;
          }
        }
        if (!ejecutado && s.sino) await ejecutarBloque(s.sino);
      } else if (s.tipo === "Mientras") {
        let iter = 0;
        while (evaluar(s.cond)) {
          if (++iter > MAX_ITERACIONES) throw new Error("Limite de seguridad de iteraciones alcanzado.");
          await ejecutarBloque(s.cuerpo);
        }
      } else if (s.tipo === "RepetirHasta") {
        let iter = 0;
        do {
          if (++iter > MAX_ITERACIONES) throw new Error("Limite de seguridad de iteraciones alcanzado.");
          await ejecutarBloque(s.cuerpo);
        } while (!evaluar(s.cond));
      }
    }
  }

  await ejecutarBloque(ast.sentencias);
}
