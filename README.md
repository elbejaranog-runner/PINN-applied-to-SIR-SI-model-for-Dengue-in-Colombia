# PINN para el modelo determinista SIR–SI de dengue en el Valle del Cauca

**Elián Steven Bejarano González y Johan Sebastian Sosa Amado**  
Universidad Nacional de Colombia · Inteligencia Artificial  
Profesor Darwin Eduardo Martinez Riano, Ph. D.

El proyecto implementa una red neuronal informada por las ecuaciones del modelo SIR–SI de la monografía. Analiza los ocho años disponibles en `merged_dataset_dengue.csv`: 2017–2024, con 167.574 registros del Valle del Cauca agregados en 417 semanas.

## Entregables

- `entrega/Poster_PINN_Dengue.pdf`: póster visual de 90 × 120 cm para Inteligencia Artificial.
- `entrega/Poster_PINN_Dengue_LaTeX.zip`: plantilla editable del póster. Compilar `poster_ia.tex` con pdfLaTeX; requiere `beamerposter` y `type1cm`. Las figuras se regeneran con `python -m src.figuras_poster` y el PDF con `python compilar_poster.py`.
- `entrega/Articulo_PINN_Dengue_aclarado.pdf`: artículo en la plantilla UNAL con aclaraciones de alcance en las figuras.
- `articulo/main.tex`: fuente editable, bibliografía y figuras del artículo.
- `src/`: implementación en Python, preparación de datos y generación de resultados.
- `datos/serie_semanal.csv`: serie agregada utilizada en todos los experimentos.
- `datos/auditoria.json`: filtros, cobertura, recuentos y huellas SHA-256 de los archivos.
- `resultados/`: métricas, predicciones, historiales y pesos entrenados en formato PyTorch.
- `tests/`: pruebas del sistema diferencial, la observación, las restricciones y las derivadas.

## Modelo y arquitectura

El sistema representa proporciones humanas `(Sh, Ih, Rh)` y vectoriales `(Sv, Iv)`. Las tasas de transmisión humana, transmisión vectorial y recuperación son constantes y se estiman junto con la red. La mortalidad vectorial se fija en 0,10 por día.

La red recibe el tiempo normalizado y devuelve cinco logits. Un anclaje en el estado inicial y dos funciones softmax garantizan positividad, suma humana y vectorial igual a uno y condición inicial exacta. Las tasas se parametrizan con sigmoid dentro de las cotas de la monografía.

La observación semanal integra `beta_h * Sh * Iv` mediante cinco nodos de Gauss–Legendre y multiplica por `rho * N_ref`. Por tanto, la red se compara con nuevos casos durante cada semana. El compartimiento `Ih` representa una proporción infectada instantánea.

Se usa `rho = 0.20` y `N_ref = 4 658 811`. Esta última cantidad es la población de referencia de 2022 indicada en la monografía, mantenida constante para toda la serie. Las tasas se interpretan condicionalmente a estos supuestos y al estado inicial. La columna `confirmados` permite reconocer los casos confirmados; la variable objetivo `casos` conserva tanto probables como confirmados, de acuerdo con la definición utilizada en el trabajo de grado.

## Ejecución

Se utilizó Python 3.12 y CPU con dos hilos. Las versiones exactas están en `requirements.txt` y `resultados/entorno.json`. Desde la carpeta del proyecto:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m unittest discover -s tests -v
.venv\Scripts\python.exe -u -m src.experimentos
.venv\Scripts\python.exe -m src.verificar_resultados
.venv\Scripts\python.exe -m src.figuras
.venv\Scripts\python.exe -m src.informe
.venv\Scripts\python.exe compilar_articulo.py
```

La serie agregada está incluida. Para reconstruirla desde la fuente original:

```powershell
.venv\Scripts\python.exe -m src.preparar_datos --csv "C:\ruta\merged_dataset_dengue.csv"
```

La secuencia completa también se ejecuta con `./reproducir.ps1`. La opción `-SoloInforme` regenera figuras, tablas y PDF a partir de los resultados guardados, sin entrenar nuevamente. `-Csv` acepta la ruta del archivo original.

La compilación del artículo requiere una distribución LaTeX con `pdflatex` y `bibtex`. La plantilla usa, entre otros, `babel-spanish`, `tcolorbox`, `pgfplots`, `fncychap`, `ncctools`, `sttools`, `pdfpages`, `listings`, `xifthen`, `tocbibind` y `fancyhdr`. Se mantiene la clase `article-unal.cls` suministrada. El programa de compilación comprueba que el PDF no exceda seis páginas.

## Experimentos

La comparación adicional de pérdidas se ejecuta con:

```powershell
.venv\Scripts\python.exe -u -m src.comparar_perdidas --reanudar
.venv\Scripts\python.exe -m src.verificar_comparacion
.venv\Scripts\python.exe -m src.informe_comparacion
```

Este control cruza condiciones iniciales explícitas o exactas con observación de los cinco estados o solamente incidencia. Las cuatro variantes usan la misma red 3×64, los pesos `(datos, inicial, física) = (1, 10, 10)`, 5.000 pasos de Adam y hasta 1.500 iteraciones de L-BFGS, con dos semillas. Los residuos se expresan en escala semanal y los casos se dividen por `rho * N_ref`. Los resultados se guardan en `resultados/comparacion_perdidas` y la nota técnica se genera en `entrega/Comparacion_perdidas_PINN.pdf`.

`src/pinn.py` restaura los mejores pesos de Adam antes de L-BFGS. `src/pinn_original.py` conserva la implementación del experimento multianual original y `src/experimentos.py` la utiliza para reproducir sus resultados publicados. La comparación adicional usa el optimizador corregido y un calendario decreciente de aprendizaje; el archivo anterior permite distinguir cambios de implementación y resultados históricos.

1. **Selección temporal:** entrenamiento con 313 semanas de 2017–2022 y validación con 52 semanas de 2023. Se comparan 2×32, 3×32 y 3×64 neuronas con peso físico 1, y 3×32 con peso físico 10.
2. **Prueba temporal:** reentrenamiento de la configuración elegida con 2017–2023; evaluación en las 52 semanas de 2024.
3. **Ajuste completo:** las 417 semanas, con semillas 2026 y 2027. La configuración se mantiene como fue seleccionada en la evaluación temporal.
4. **Control sintético:** 26 semanas sin ruido, generadas con tasas conocidas `(0.35, 0.45, 0.10)` y evaluadas también mediante reintegración de las tasas aprendidas.

Cada entrenamiento tiene 2500 pasos de Adam y hasta 500 iteraciones de L-BFGS. El estado seleccionado minimiza la pérdida completa entre los puntos registrados durante Adam y las evaluaciones de L-BFGS. Los historiales conservan las dos fases; el gradiente final se registra por separado.

Los cálculos de normalización, los puntos de colocación y la pérdida usan únicamente el intervalo de entrenamiento de cada experimento. La validación elige la arquitectura. El año de prueba no interviene en esa elección. El ajuste completo se informa como retrospectivo.

<!-- COMPARACION_INICIO -->
## Resultados de la comparación controlada

La adaptación usa tres términos de pérdida y conserva las mismas ecuaciones SIR–SI. Las cifras siguientes son medias de dos semillas en datos sintéticos; no son resultados nuevos sobre Sivigila.

| Observación y condición inicial | Error medio de tasas (%) | RMSE PINN | RMSE al reintegrar |
|---|---:|---:|---:|
| Estados / CI explícita | 0.023 | 69.13 | 54.10 |
| Estados / CI exacta | 0.033 | 34.18 | 49.98 |
| Incidencia / CI explícita | 34.922 | 1945.30 | 1985.80 |
| Incidencia / CI exacta | 23.213 | 1138.62 | 1171.33 |

El RMSE está expresado en casos semanales. El error de tasas promedia los errores relativos absolutos de beta_h, beta_v y gamma. Los rangos entre semillas y las tasas de cada ejecución se incluyen en la nota técnica `entrega/Comparacion_perdidas_PINN.pdf`.

Las ocho ejecuciones restauran los mejores pesos de Adam antes de L-BFGS. El control conserva X0, rho y la población como cantidades conocidas. Los casos reales mantienen la incertidumbre sobre esas cantidades y requieren una evaluación separada.
<!-- COMPARACION_FIN -->

## Resultados e interpretación del experimento original

La configuración seleccionada es una red de **tres capas ocultas de 64 neuronas**, con 8.773 pesos y sesgos y tres parámetros adicionales para las tasas. En el ajuste completo, la primera semilla obtiene RMSE **44,86 casos** y R² **0,9952**. Al integrar las ecuaciones con esas mismas tasas, el RMSE aumenta a **1.468,23 casos**. Esto demuestra que el buen ajuste de la salida neuronal no basta para validar las tasas como solución del modelo determinista.

La extrapolación directa a 2024 obtiene RMSE **25.922,05 casos**. La configuración ejecutada no es un pronosticador validado. El artículo examina esta falla, la sensibilidad a la inicialización y la diferencia entre restricciones poblacionales exactas y cumplimiento aproximado de las ecuaciones.

Los resultados completos están en `resultados/resumen.json`, `evaluacion_temporal.json`, `ajustes_completos.json` y `sintetico.json`. Las predicciones permiten reconstruir todas las métricas sin volver a entrenar. Las figuras adicionales `prueba_temporal`, `entrenamiento_control` y `serie` se incluyen en `articulo/figuras` como material de apoyo.

## Organización del código

| Módulo | Función |
|---|---|
| `src/preparar_datos.py` | Lectura por bloques, filtro territorial, calendario y auditoría |
| `src/modelo.py` | Ecuaciones SIR–SI, condiciones iniciales, DOP853 y métricas |
| `src/pinn.py` | MLP, restricciones, diferenciación automática, pérdidas y optimización |
| `src/pinn_original.py` | Implementación conservada para reproducir el experimento original |
| `src/comparar_perdidas.py` | Comparación controlada de observación y condición inicial |
| `src/informe_comparacion.py` | Tablas, gráfica y nota técnica de la comparación |
| `src/experimentos.py` | Separación temporal, selección de PINN y control sintético |
| `src/figuras.py` | Diagramas y gráficas a partir de archivos guardados |
| `src/informe.py` | Tablas y texto numérico del artículo |
| `src/verificar_resultados.py` | Revisión independiente de métricas, cuadratura y precisión del integrador |
| `compilar_articulo.py` | Compilación LaTeX y control del número de páginas |

Para recuperar un modelo se carga su archivo `.pt` con PyTorch, se construye `StatePINN` con `x0`, `horizon`, `width` y `depth` guardados y se aplica `load_state_dict`. La función `weekly` devuelve la incidencia semanal estimada. Los archivos distribuidos contienen estados y configuraciones de estas ejecuciones.

## Fuentes

Los datos corresponden al evento 210 de INS–Sivigila en el archivo suministrado. El modelo determinista, las cotas y los supuestos iniciales proceden de la monografía de Elián Steven Bejarano González. El artículo cita los antecedentes científicos de PINNs y modelos vector–huésped; la bibliografía completa está en `articulo/referencias.bib`.

Repositorio del proyecto: https://github.com/elbejaranog-runner/PINN-applied-to-SIR-SI-model-for-Dengue-in-Colombia

## Ensayo de refuerzo físico y escala del control sintético

El punto de retorno es el commit `93330a9`, marcado como `respaldo-pinn-antes-mejora`. Se continuó el entrenamiento desde los pesos originales con peso físico 10 o 100, 600 pasos de Adam a 0,0001 y hasta 600 iteraciones de L-BFGS. Se mantuvieron la red, las ecuaciones, las condiciones iniciales y las 417 semanas.

El criterio previo exige, en ambas semillas, no aumentar el RMSE de la PINN y reducir tanto el RMSE de reintegración como la discrepancia entre ambas trayectorias. Este ensayo evalúa ajuste retrospectivo, no pronóstico.

| Variante | Semilla | RMSE PINN | RMSE reintegración | Discrepancia PINN–EDO |
|---|---:|---:|---:|---:|
| Original | 2026 | 44.86 | 1468.23 | 1467.07 |
| Original | 2027 | 45.17 | 1643.73 | 1642.22 |
| Refuerzo físico 10 | 2026 | 43.87 | 1612.87 | 1610.85 |
| Refuerzo físico 10 | 2027 | 44.68 | 1630.46 | 1629.12 |
| Refuerzo físico 100 | 2026 | 46.57 | 1710.60 | 1708.28 |
| Refuerzo físico 100 | 2027 | 46.81 | 1690.33 | 1687.55 |

Se conserva la versión original: ninguna variante satisface el criterio en ambas semillas.

La decisión se limita a estas dos continuaciones del entrenamiento y al presupuesto fijado. No establece que otra parametrización o estrategia de optimización sea incapaz de mejorar la PINN.

La curva reintegrada de la figura 2 es una comprobación de las tasas estimadas por la PINN. Su discrepancia identifica una limitación de ese entrenamiento y esos parámetros; no permite concluir que las ecuaciones diferenciales sean inadecuadas para modelar epidemias. La capacidad de esta formulación concreta, con tasas constantes durante ocho años, requiere una evaluación propia.

El control original de 26 semanas es una prueba matemática sin calibración a la magnitud de Sivigila. Sus cientos de miles de casos semanales son simulados y no deben interpretarse como registros ni como un escenario validado para el Valle del Cauca.

El control adicional usa 52 semanas, tasas conocidas (0,12; 0,20; 0,10) por día y la regla inicial del modelo aplicada a 196 casos. Mantiene rho=0,20 y N=4.658.811; produce 166.50 casos en la primera semana y un máximo de 2236.65 dentro de las 52 semanas, frente a 3091 observados. El intervalo simulado representa una fase de crecimiento, no un ciclo epidémico completo. Esta compatibilidad de magnitud no equivale a validación epidemiológica. No se recortó ni reescaló la salida de la simulación.

En ese control, el RMSE de la PINN es 3.25 y el de la reintegración es 63.53 casos semanales. Los errores relativos de beta_h, beta_v y gamma son, respectivamente, 14.10 %, 33.98 %, 15.66 %; el ajuste de incidencia no implica recuperación exacta de tasas.

Para reproducir: `python -m src.ensayo_mejora`, `python -m src.verificar_ensayo` y `python -m src.informe_ensayo`. Los resultados se guardan en `resultados/ensayo_mejora`.
