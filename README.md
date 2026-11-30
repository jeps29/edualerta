# EduAlerta

Sistema de alerta temprana de riesgo académico. Proyecto del curso Lenguajes de Programación.
Usa tres paradigmas:

| Paradigma | Lenguaje | Archivo | Qué hace |
| --- | --- | --- | --- |
| Funcional | Haskell | `haskell/Indicadores.hs` | Calcula promedio ponderado, % asistencia, % entregas y tendencia (RF03–RF05) |
| Lógico | SWI-Prolog | `prolog/reglas.pl` | Clasifica el riesgo, explica las causas y recomienda acciones (RF06–RF08, RF11) |
| Multiparadigma | Python | `edualerta.py` | Carga y valida los CSV, une los módulos y genera reportes (RF01, RF02, RF09–RF11) |

## 1. Instalar (una sola vez)

- **Python 3.9 o superior:** https://www.python.org/downloads/
- **Haskell (GHC):** https://www.haskell.org/ghcup/ (en Windows, el instalador de GHCup).
- **SWI-Prolog:** https://www.swi-prolog.org/download/stable. En Windows, marquen la opción *Add swipl to the PATH*.

Para comprobar la instalación, abran una terminal y escriban:

```
python --version
ghc --version
swipl --version
```

## 2. Ejecutar

**Windows:** doble clic en `ejecutar.bat`, o en la terminal:

```
cd haskell
ghc -O -o indicadores Indicadores.hs
cd ..
python edualerta.py
```

**Linux / macOS:** `bash ejecutar.sh`

El paso de `ghc` solo se hace la primera vez o cuando cambien `Indicadores.hs`.

## 3. Probar los requerimientos

```
python pruebas.py
```

Ejecuta 11 pruebas, una por requerimiento (RF01–RF11). Por ejemplo, comprueba que Ana Quispe
tiene promedio 10.00, asistencia 68.75 % y riesgo alto. También comprueba que, si la asistencia
mínima sube de 70 % a 80 %, cambia la clasificación de un estudiante sin modificar el código.

## 4. Cambiar los umbrales (RF11)

Editen `datos/umbrales.csv`, o usen otro archivo:

```
python edualerta.py --umbrales mis_umbrales.csv
```

| Parámetro | Valor por defecto | Significado |
| --- | --- | --- |
| nota | 10.5 | Promedio mínimo |
| asistencia | 70 | % mínimo de asistencia |
| entregas | 70 | % mínimo de tareas entregadas |
| caida | 2 | Puntos de caída entre las dos últimas notas para considerarla tendencia negativa |

## 5. Datos de entrada (`datos/`)

| Archivo | Columnas |
| --- | --- |
| estudiantes.csv | codigo, nombres, carrera, ciclo, tutor |
| notas.csv | codigo, curso, evaluacion, semana, peso, nota |
| asistencias.csv | codigo, curso, sesion, asistio (si/no) |
| entregas.csv | codigo, curso, tarea, entregada (si/no) |
| umbrales.csv | parametro, valor, descripcion |

Son datos de prueba inventados: 12 estudiantes, 2 cursos (LP y BD) y 4 registros con errores
a propósito para probar la validación.

## 6. Resultados (`salida/`)

| Archivo | Contenido |
| --- | --- |
| reporte_tutor_T05.csv, reporte_tutor_T08.csv | Tutorados ordenados de mayor a menor riesgo, con causas y acciones |
| alertas_estudiantes.txt | Mensaje para cada estudiante en riesgo medio o alto |
| estadisticas.txt | Cantidad por nivel de riesgo, por curso y promedio general |
| errores_validacion.csv | Registros descartados y el motivo |

## 7. Probar Prolog por separado (opcional)

```
swipl prolog/reglas.pl
?- assertz(umbral(nota,10.5)), assertz(umbral(asistencia,70)), assertz(umbral(entregas,70)), assertz(umbral(caida,2)).
?- assertz(promedio(ana,lp,10.0)), assertz(asistencia(ana,lp,68.75)), assertz(entregas(ana,lp,60.0)), assertz(tendencia(ana,lp,-2.0)).
?- explicar(ana, lp, Nivel, Causas, Acciones).
```

## Cómo se conectan los módulos

1. Python lee y valida los CSV y agrupa los datos por estudiante y curso.
2. Python envía los datos al ejecutable de Haskell por la entrada estándar. Haskell devuelve los indicadores.
3. Python convierte los indicadores y los umbrales en hechos de Prolog y los envía a `swipl`. Prolog devuelve nivel, causas y acciones.
4. Python arma los objetos `Alerta` y escribe los reportes.
