"""
EduAlerta - Pruebas de los criterios de verificación (RF01 a RF11).
Uso:  python pruebas.py
"""
import csv
import tempfile
import unittest
from pathlib import Path

import edualerta as ea


class PruebasEduAlerta(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.r = ea.ejecutar(salida=Path(cls.tmp.name) / "salida")
        cls.por_clave = {(a.estudiante.codigo, a.curso): a for a in cls.r["alertas"]}
        cls.ana = cls.por_clave[("U2023101", "LP")]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_rf01_carga(self):
        self.assertEqual(len(self.r["alertas"]), 24)  # 12 estudiantes x 2 cursos

    def test_rf02_validacion(self):
        self.assertEqual(len(self.r["errores"]), 4)

    def test_rf03_promedio_ponderado(self):
        # (13*0.2 + 10*0.2 + 8*0.3) / 0.7 = 10.00
        self.assertAlmostEqual(self.ana.indicadores.promedio, 10.00, places=2)

    def test_rf04_porcentajes(self):
        self.assertAlmostEqual(self.ana.indicadores.asistencia, 68.75, places=2)  # 11 de 16
        self.assertAlmostEqual(self.ana.indicadores.entregas, 60.00, places=2)    # 3 de 5

    def test_rf05_tendencia(self):
        self.assertAlmostEqual(self.ana.indicadores.tendencia, -2.00, places=2)   # 8 - 10

    def test_rf06_riesgo_alto(self):
        self.assertEqual(self.ana.nivel, "alto")

    def test_rf07_explicacion(self):
        for a in self.r["alertas"]:
            if a.nivel != "bajo":
                self.assertGreaterEqual(len(a.causas), 1)
        self.assertIn("inasistencia", self.ana.causas)

    def test_rf08_acciones(self):
        self.assertIn("Citar a entrevista con el tutor", self.ana.acciones)
        self.assertIn("Derivar a asesoría del curso", self.ana.acciones)

    def test_rf09_reporte_ordenado(self):
        ruta = Path(self.tmp.name) / "salida" / "reporte_tutor_T05.csv"
        with open(ruta, encoding="utf-8-sig") as f:
            niveles = [fila["nivel"] for fila in csv.DictReader(f)]
        orden = [ea.ORDEN_RIESGO[n.lower()] for n in niveles]
        self.assertEqual(orden, sorted(orden))

    def test_rf10_estadisticas(self):
        self.assertEqual(sum(self.r["conteo"].values()), len(self.r["alertas"]))

    def test_rf11_umbral_configurable(self):
        # Subir la asistencia mínima de 70 % a 80 % sin tocar el código
        with tempfile.TemporaryDirectory() as d:
            archivo = Path(d) / "umbrales.csv"
            archivo.write_text("parametro,valor\nnota,10.5\nasistencia,80\nentregas,70\ncaida,2\n",
                               encoding="utf-8")
            r2 = ea.ejecutar(archivo_umbrales=archivo, salida=Path(d) / "salida")
        andres = {(a.estudiante.codigo, a.curso): a for a in r2["alertas"]}[("U2023110", "LP")]
        self.assertEqual(self.por_clave[("U2023110", "LP")].nivel, "bajo")  # 75 % con umbral 70
        self.assertEqual(andres.nivel, "medio")                             # 75 % con umbral 80


if __name__ == "__main__":
    unittest.main(verbosity=2)
