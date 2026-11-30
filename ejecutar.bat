@echo off
chcp 65001 > nul
cd /d "%~dp0"
if not exist haskell\indicadores.exe (
  echo Compilando el modulo de Haskell...
  cd haskell
  ghc -O -o indicadores Indicadores.hs || goto error
  cd ..
)
python edualerta.py %*
echo.
pause
exit /b 0
:error
echo Error al compilar. Verifique que GHC este instalado: ghc --version
pause
