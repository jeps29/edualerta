-- =====================================================================
-- EduAlerta - Módulo de indicadores (PARADIGMA FUNCIONAL - Haskell)
-- Requerimientos: RF03 (promedio ponderado), RF04 (% asistencia y
-- % entregas) y RF05 (tendencia de notas).
--
-- Entrada (stdin), una línea por estudiante y curso:
--   codigo|curso|peso:nota,peso:nota,...|1,0,1,...|1,1,0,...
--   (notas en orden cronológico; asistencias y entregas: 1 = sí, 0 = no)
-- Salida (stdout), una línea por estudiante y curso:
--   codigo|curso|promedio|asistencia%|entregas%|tendencia
-- =====================================================================
module Main where

import Data.List (intercalate)
import Text.Printf (printf)

-- Tipo de dato inmutable para una evaluación
data Nota = Nota { peso :: Double, valor :: Double }

-- RF03: función pura. Mismas notas -> mismo promedio, siempre.
promedioPonderado :: [Nota] -> Double
promedioPonderado [] = 0
promedioPonderado ns = sum (map (\n -> peso n * valor n) ns) / sum (map peso ns)

-- RF04: porcentaje de valores verdaderos (asistió / entregó)
porcentaje :: [Bool] -> Double
porcentaje [] = 0
porcentaje xs = 100 * fromIntegral (length (filter id xs)) / fromIntegral (length xs)

-- RF05: diferencia entre la última y la penúltima nota
tendencia :: [Double] -> Double
tendencia xs = case reverse xs of
  (u:p:_) -> u - p
  _       -> 0

-- ---------------------------------------------------------------------
-- Lectura y escritura del formato de texto (funciones puras)
-- ---------------------------------------------------------------------
dividir :: Char -> String -> [String]
dividir c s = case break (== c) s of
  (a, [])    -> [a]
  (a, _:r)   -> a : dividir c r

leerNota :: String -> Nota
leerNota s = case dividir ':' s of
  [p, v] -> Nota (read p) (read v)
  _      -> error ("Nota mal formada: " ++ s)

leerBools :: String -> [Bool]
leerBools "" = []
leerBools s  = map (== "1") (dividir ',' s)

dosDecimales :: Double -> String
dosDecimales = printf "%.2f"

procesar :: String -> String
procesar linea = case dividir '|' linea of
  [cod, curso, ns, as, es] ->
    let notas = if null ns then [] else map leerNota (dividir ',' ns)
    in intercalate "|" ( [cod, curso] ++ map dosDecimales
         [ promedioPonderado notas
         , porcentaje (leerBools as)
         , porcentaje (leerBools es)
         , tendencia (map valor notas) ] )
  _ -> "ERROR|" ++ linea

-- Composición de funciones: leer líneas, descartar vacías, procesar, unir.
main :: IO ()
main = interact (unlines . map procesar . filter (not . null) . lines)
