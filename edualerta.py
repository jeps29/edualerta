"""
EduAlerta - Programa principal (PARADIGMA MULTIPARADIGMA - Python)

Requerimientos: RF01 (cargar CSV), RF02 (validar), RF09 (reportes),
RF10 (estadísticas) y RF11 (umbrales configurables).

Python combina tres estilos:
  - Imperativo: leer archivos, validar y escribir reportes paso a paso.
  - Orientado a objetos: clases Estudiante, Indicadores y Alerta.
  - Funcional: sorted/lambda, comprensiones, filter y Counter.
Además integra los otros dos paradigmas:
  - Llama al ejecutable de Haskell (indicadores) con subprocess.
  - Envía hechos a SWI-Prolog (reglas.pl) y lee el diagnóstico.

Uso:
  python edualerta.py                         # umbrales de datos/umbrales.csv
  python edualerta.py --umbrales otro.csv     # otros umbrales (RF11)
"""
import argparse
import csv
import os
import shutil
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

BASE = Path(__file__).resolve().parent
DATOS = BASE / "datos"
SALIDA = BASE / "salida"
HASKELL = BASE / "haskell" / ("indicadores.exe" if os.name == "nt" else "indicadores")
PROLOG = BASE / "prolog" / "reglas.pl"

ORDEN_RIESGO = {"alto": 0, "medio": 1, "bajo": 2}
CAUSAS_TEXTO = {
    "nota_baja": "promedio bajo el mínimo",
    "inasistencia": "asistencia bajo el mínimo",
    "entregas_incompletas": "tareas entregadas bajo el mínimo",
    "tendencia_negativa": "sus notas están bajando",
}


# ---------------------------------------------------------------------
# Programación orientada a objetos: entidades del dominio
# ---------------------------------------------------------------------
@dataclass
class Estudiante:
    codigo: str
    nombres: str
    carrera: str
    ciclo: str
    tutor: str


@dataclass
class Indicadores:
    promedio: float
    asistencia: float
    entregas: float
    tendencia: float


@dataclass
class Alerta:
    estudiante: Estudiante
    curso: str
    indicadores: Indicadores
    nivel: str
    causas: list = field(default_factory=list)
    acciones: list = field(default_factory=list)

    def mensaje(self) -> str:
        i = self.indicadores
        causas = ", ".join(CAUSAS_TEXTO[c] for c in self.causas) or "ninguna"
        acciones = "\n    - ".join(self.acciones) or "Ninguna"
        return (
            f"Estudiante: {self.estudiante.nombres} ({self.estudiante.codigo}) | Curso: {self.curso}\n"
            f"  Nivel de riesgo: {self.nivel.upper()}\n"
            f"  Promedio: {i.promedio:.2f} | Asistencia: {i.asistencia:.2f} % | "
            f"Entregas: {i.entregas:.2f} % | Tendencia: {i.tendencia:+.2f}\n"
            f"  Causas: {causas}\n"
            f"  Recomendaciones:\n    - {acciones}\n"
        )


# ---------------------------------------------------------------------
# RF01 y RF02: carga y validación (estilo imperativo)
# ---------------------------------------------------------------------
def leer_csv(ruta: Path) -> list:
    with open(ruta, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def cargar_umbrales(ruta: Path) -> dict:
    return {fila["parametro"]: float(fila["valor"]) for fila in leer_csv(ruta)}


def cargar_y_validar(carpeta: Path):
    errores = []
    estudiantes = {}
    for n, f in enumerate(leer_csv(carpeta / "estudiantes.csv"), start=2):
        if not all(f.values()):
            errores.append(("estudiantes.csv", n, "campos vacíos"))
            continue
        estudiantes[f["codigo"]] = Estudiante(f["codigo"], f["nombres"], f["carrera"], f["ciclo"], f["tutor"])

    grupos = defaultdict(lambda: {"notas": [], "asistencias": [], "entregas": []})

    def registrar(archivo, n, fila, motivo):
        errores.append((archivo, n, f"{motivo}: {','.join(fila.values())}"))

    for n, f in enumerate(leer_csv(carpeta / "notas.csv"), start=2):
        if not all(f.values()):
            registrar("notas.csv", n, f, "campos vacíos"); continue
        if f["codigo"] not in estudiantes:
            registrar("notas.csv", n, f, "código de estudiante inexistente"); continue
        try:
            nota, peso, semana = float(f["nota"]), float(f["peso"]), int(f["semana"])
        except ValueError:
            registrar("notas.csv", n, f, "valor no numérico"); continue
        if not 0 <= nota <= 20:
            registrar("notas.csv", n, f, "nota fuera del rango 0-20"); continue
        if not 0 < peso <= 1:
            registrar("notas.csv", n, f, "peso fuera del rango 0-1"); continue
        grupos[(f["codigo"], f["curso"])]["notas"].append((semana, peso, nota))

    for archivo, clave, campo in (("asistencias.csv", "asistencias", "asistio"),
                                  ("entregas.csv", "entregas", "entregada")):
        for n, f in enumerate(leer_csv(carpeta / archivo), start=2):
            if not all(f.values()):
                registrar(archivo, n, f, "campos vacíos"); continue
            if f["codigo"] not in estudiantes:
                registrar(archivo, n, f, "código de estudiante inexistente"); continue
            if f[campo] not in ("si", "no"):
                registrar(archivo, n, f, f"'{campo}' debe ser si/no"); continue
            grupos[(f["codigo"], f["curso"])][clave].append(f[campo] == "si")

    return estudiantes, dict(grupos), errores


# ---------------------------------------------------------------------
# Integración con Haskell (paradigma funcional)
# ---------------------------------------------------------------------
def calcular_indicadores(grupos: dict) -> dict:
    lineas = []
    for (codigo, curso), g in grupos.items():
        notas = ",".join(f"{p}:{v}" for _, p, v in sorted(g["notas"]))  # orden cronológico
        asis = ",".join("1" if x else "0" for x in g["asistencias"])
        entr = ",".join("1" if x else "0" for x in g["entregas"])
        lineas.append(f"{codigo}|{curso}|{notas}|{asis}|{entr}")
    r = subprocess.run([str(HASKELL)], input="\n".join(lineas) + "\n",
                       capture_output=True, text=True, check=True)
    resultado = {}
    for linea in r.stdout.splitlines():
        codigo, curso, *valores = linea.split("|")
        resultado[(codigo, curso)] = Indicadores(*map(float, valores))
    return resultado


# ---------------------------------------------------------------------
# Integración con Prolog (paradigma lógico)
# ---------------------------------------------------------------------
def atomo(texto: str) -> str:
    return "'" + texto.replace("\\", "\\\\").replace("'", "\\'") + "'"


def clasificar(indicadores: dict, umbrales: dict) -> dict:
    hechos = [f"umbral({k}, {v})." for k, v in umbrales.items()]
    for (codigo, curso), i in indicadores.items():
        e, c = atomo(codigo), atomo(curso)
        hechos += [f"promedio({e}, {c}, {i.promedio}).",
                   f"asistencia({e}, {c}, {i.asistencia}).",
                   f"entregas({e}, {c}, {i.entregas}).",
                   f"tendencia({e}, {c}, {i.tendencia})."]
    entorno = dict(os.environ, LANG="C.UTF-8", LC_ALL="C.UTF-8")
    r = subprocess.run(["swipl", "-q", "-g", "main", "-t", "halt", str(PROLOG)],
                       input="\n".join(hechos) + "\n", capture_output=True,
                       text=True, encoding="utf-8", check=True, env=entorno)
    diagnostico = {}
    for linea in r.stdout.splitlines():
        codigo, curso, nivel, causas, acciones = linea.split("|")
        diagnostico[(codigo, curso)] = (nivel,
                                        [c for c in causas.split(",") if c],
                                        [a for a in acciones.split(";") if a])
    return diagnostico


# ---------------------------------------------------------------------
# RF09 y RF10: reportes y estadísticas (estilo funcional)
# ---------------------------------------------------------------------
def ordenar(alertas: list) -> list:
    return sorted(alertas, key=lambda a: (ORDEN_RIESGO[a.nivel], a.indicadores.promedio))


def generar_reportes(alertas: list, errores: list, umbrales: dict, salida: Path) -> dict:
    salida.mkdir(exist_ok=True)

    # Reporte del tutor: uno por tutor, ordenado de mayor a menor riesgo
    tutores = sorted({a.estudiante.tutor for a in alertas})
    for tutor in tutores:
        propias = ordenar([a for a in alertas if a.estudiante.tutor == tutor])
        with open(salida / f"reporte_tutor_{tutor}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f)
            w.writerow(["nivel", "codigo", "estudiante", "curso", "promedio", "asistencia_%",
                        "entregas_%", "tendencia", "causas", "acciones_recomendadas"])
            for a in propias:
                i = a.indicadores
                w.writerow([a.nivel.upper(), a.estudiante.codigo, a.estudiante.nombres, a.curso,
                            f"{i.promedio:.2f}", f"{i.asistencia:.2f}", f"{i.entregas:.2f}",
                            f"{i.tendencia:+.2f}", "; ".join(CAUSAS_TEXTO[c] for c in a.causas),
                            "; ".join(a.acciones)])

    # Alertas individuales: solo estudiantes en riesgo medio o alto
    en_riesgo = list(filter(lambda a: a.nivel != "bajo", ordenar(alertas)))
    with open(salida / "alertas_estudiantes.txt", "w", encoding="utf-8") as f:
        f.write("EDUALERTA - ALERTAS PARA ESTUDIANTES\n" + "=" * 60 + "\n\n")
        f.writelines(a.mensaje() + "\n" for a in en_riesgo)

    # Estadísticas de la sección
    conteo = Counter(a.nivel for a in alertas)
    por_curso = Counter((a.curso, a.nivel) for a in alertas)
    cursos = sorted({a.curso for a in alertas})
    promedio_general = sum(a.indicadores.promedio for a in alertas) / len(alertas)
    lineas = ["EDUALERTA - ESTADÍSTICAS DE LA SECCIÓN", "=" * 60,
              "Umbrales usados: " + ", ".join(f"{k} = {v:g}" for k, v in umbrales.items()),
              f"Registros evaluados (estudiante-curso): {len(alertas)}",
              f"Promedio general: {promedio_general:.2f}", "",
              "Por nivel de riesgo:"]
    lineas += [f"  {n.upper():<6} {conteo[n]:>3}" for n in ORDEN_RIESGO]
    lineas += ["", "Por curso (alto / medio / bajo):"]
    lineas += [f"  {c:<4} {por_curso[(c, 'alto')]} / {por_curso[(c, 'medio')]} / {por_curso[(c, 'bajo')]}"
               for c in cursos]
    lineas += ["", f"Registros descartados por validación: {len(errores)}"]
    (salida / "estadisticas.txt").write_text("\n".join(lineas) + "\n", encoding="utf-8")

    with open(salida / "errores_validacion.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["archivo", "linea", "motivo"])
        w.writerows(errores)

    return {"conteo": conteo, "promedio_general": promedio_general, "texto": "\n".join(lineas)}


# ---------------------------------------------------------------------
# Orquestación
# ---------------------------------------------------------------------
def ejecutar(carpeta=DATOS, archivo_umbrales=None, salida=SALIDA) -> dict:
    verificar_herramientas()
    umbrales = cargar_umbrales(Path(archivo_umbrales or carpeta / "umbrales.csv"))
    estudiantes, grupos, errores = cargar_y_validar(Path(carpeta))           # Python
    indicadores = calcular_indicadores(grupos)                               # Haskell
    diagnostico = clasificar(indicadores, umbrales)                          # Prolog
    alertas = [Alerta(estudiantes[c], cu, indicadores[(c, cu)], *diagnostico[(c, cu)])
               for (c, cu) in indicadores]
    resumen = generar_reportes(alertas, errores, umbrales, Path(salida))     # Python
    return {"alertas": alertas, "errores": errores, "umbrales": umbrales, **resumen}


def verificar_herramientas():
    if not HASKELL.exists():
        sys.exit(f"No se encontró {HASKELL.name}. Compílelo primero:\n"
                 f"  cd haskell && ghc -O -o indicadores Indicadores.hs")
    if shutil.which("swipl") is None:
        sys.exit("No se encontró SWI-Prolog (swipl). Instálelo desde https://www.swi-prolog.org")


def main():
    parser = argparse.ArgumentParser(description="EduAlerta: alerta temprana de riesgo académico")
    parser.add_argument("--umbrales", help="CSV de umbrales (por defecto datos/umbrales.csv)")
    args = parser.parse_args()

    r = ejecutar(archivo_umbrales=args.umbrales)
    print(r["texto"])
    print("\nEstudiantes en riesgo ALTO:")
    for a in filter(lambda a: a.nivel == "alto", ordenar(r["alertas"])):
        print(f"  - {a.estudiante.nombres:<22} {a.curso}  prom {a.indicadores.promedio:5.2f}  "
              f"asist {a.indicadores.asistencia:6.2f} %  tutor {a.estudiante.tutor}")
    print(f"\nReportes generados en: {SALIDA}")


if __name__ == "__main__":
    main()
