"""Construye tablas y texto de resultados desde los archivos de las ejecuciones."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ART=Path('articulo')
RES=Path('resultados')


def load(name):
    return json.loads((RES/name).read_text(encoding='utf-8'))


def fmt(x,digits=2):
    return f'{x:.{digits}f}'


def sci(x):
    a,b=f'{x:.2e}'.split('e')
    return rf'{a}\times10^{{{int(b)}}}'


def build():
    selection=load('seleccion.json')
    temporal=load('evaluacion_temporal.json')
    full=load('ajustes_completos.json')
    synthetic=load('sintetico.json')
    a,b=full
    desc=pd.read_csv('datos/descriptivos.csv')
    rows=[f"{int(r.ano)} & {int(r['count'])} & {int(r['sum'])} & {r['mean']:.2f} \\\\" for _,r in desc.iterrows()]
    (ART/'tabla_datos.tex').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    rows=[]
    for r in selection:
        label=f"{r['config']['depth']}x{r['config']['width']}"
        rows.append(f"{label} & {r['config']['physics_weight']:g} & {r['network_parameters']} & {r['train']['rmse']:.2f} & {r['validation']['rmse']:.2f} \\\\")
    (ART/'tabla_arquitecturas.tex').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    models=[('PINN 2026',a['fit']),('PINN 2027',b['fit'])]
    rows=[f"{label} & {m['rmse']:.2f} & {m['mae']:.2f} & {m['r2']:.3f} \\\\" for label,m in models]
    (ART/'tabla_ajustes.tex').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    labels={'PINN':'PINN (extrapolación)','EDO_tasas_PINN':'Verificación de tasas PINN'}
    rows=[f"{labels[label]} & {m['rmse']:.2f} & {m['mae']:.2f} \\\\" for label,m in temporal['test'].items()]
    (ART/'tabla_prueba.tex').write_text('\n'.join(rows)+'\n',encoding='utf-8')
    chosen=min(selection,key=lambda r:r['validation']['rmse'])
    improvement=100*(a['adam_end']['loss']-a['loss'])/a['adam_end']['loss']
    params_a=', '.join(f'{x:.4f}' for x in a['rates'])
    params_b=', '.join(f'{x:.4f}' for x in b['rates'])
    synthetic_params=', '.join(f'{x:.4f}' for x in synthetic['rates'])
    errors=', '.join(f'{100*x:.2f}' for x in synthetic['relative_parameter_error'])
    text=rf'''
\subsection{{Selección de arquitectura}}
La tabla~\ref{{tab:arquitecturas}} presenta la comparación temporal. La red de {chosen['config']['depth']} capas de {chosen['config']['width']} neuronas obtuvo el menor RMSE de validación: {fmt(chosen['validation']['rmse'])} casos. Sus {chosen['network_parameters']} parámetros neuronales, más tres parámetros de tasas, ofrecen mayor capacidad de representación, aunque las cuatro configuraciones presentan $R^2$ negativo en 2023. Por tanto, la elección identifica la mejor alternativa dentro del experimento, sin establecer una capacidad predictiva satisfactoria.

\begin{{table}}[htbp]\centering\footnotesize
\caption{{Comparación de redes. RMSE en casos semanales; $p$ cuenta pesos y sesgos de la MLP.}}\label{{tab:arquitecturas}}
\begin{{tabular}}{{lrrrr}}\toprule Red&$\lambda_f$&$p$&Entren.&Valid.\\\midrule
\tableinput{{tabla_arquitecturas.tex}}
\bottomrule\end{{tabular}}\end{{table}}

\subsection{{Ajuste de los ocho años}}
La PINN alcanza RMSE de {fmt(a['fit']['rmse'])} y {fmt(b['fit']['rmse'])} casos con las semillas 2026 y 2027, respectivamente (tabla~\ref{{tab:ajustes}}). La figura~\ref{{fig:ajuste}} muestra que la salida neuronal sigue los brotes sucesivos, y permite contrastarla con la trayectoria que generan sus tasas al integrar las ecuaciones.

\begin{{table}}[htbp]\centering\small
\caption{{Ajuste retrospectivo de 417 semanas. Estas métricas no corresponden al periodo de prueba.}}\label{{tab:ajustes}}
\begin{{tabular}}{{lrrr}}\toprule Ajuste&RMSE&MAE&$R^2$\\\midrule
\tableinput{{tabla_ajustes.tex}}
\bottomrule\end{{tabular}}\end{{table}}

Las tasas estimadas son $({params_a})$ para la semilla 2026 y $({params_b})$ para 2027, en el orden $(\beta_h,\beta_v,\gamma)$. La proximidad de sus errores de casos convive con diferencias en las tasas. Dos inicializaciones permiten observar esa sensibilidad, pero no construyen intervalos de confianza ni demuestran identificabilidad. Los estados vectoriales no se observan y la escala $\rho N_*$ permanece supuesta.

\begin{{figure*}}[t]\centering
\includegraphics[width=.88\textwidth]{{figuras/ajuste_completo.pdf}}
\caption{{Ajuste de toda la serie y verificación dinámica. El panel inferior integra el sistema con las tasas de la PINN, sin volver a ajustarlas. La discrepancia muestra que el ajuste neuronal no equivale a resolver exactamente el modelo.}}\label{{fig:ajuste}}
\end{{figure*}}

La conservación humana y vectorial presenta errores máximos del orden de $10^{{-16}}$, como corresponde a la construcción de las salidas. En cambio, el residual diferencial global de la primera semilla es ${sci(a['diagnostics']['residual_rmse_overall'])}$ día$^{{-1}}$. Aunque es pequeño en unidades de proporción, al reintegrar las tasas el RMSE frente a los datos aumenta a {fmt(a['ode_same_rates']['rmse'])} casos. Esta diferencia es decisiva: la penalización local permite una trayectoria neuronal que se aparta considerablemente de la solución del problema de valor inicial a lo largo de 2919 días.

En la primera ejecución completa, la pérdida baja de {fmt(a['adam_end']['loss'],5)} al terminar Adam a {fmt(a['loss'],5)} en el estado seleccionado, una reducción de {fmt(improvement,1)}\%. El gradiente final tiene norma infinito {fmt(a['gradient_inf'],5)}; no se declara convergencia por haber agotado el presupuesto. Los tiempos registrados fueron {fmt(a['seconds'],1)} y {fmt(b['seconds'],1)} segundos, con dos hilos de CPU; describen estas ejecuciones y no un ensayo aislado de rendimiento.

\subsection{{Prueba temporal y control sintético}}
La tabla~\ref{{tab:prueba}} muestra el resultado sobre 2024 después de reentrenar con 2017--2023. La extrapolación directa de la PINN presenta RMSE de {fmt(temporal['test']['PINN']['rmse'])} casos. Su conservación exacta no evita esa falla: fuera del intervalo de entrenamiento no se penaliza el residual diferencial. El residual global pasa de ${sci(temporal['diagnostics_training']['residual_rmse_overall'])}$ en el intervalo entrenado a ${sci(temporal['diagnostics_full']['residual_rmse_overall'])}$ día$^{{-1}}$ al incluir el año reservado. Estos resultados impiden atribuir capacidad de pronóstico a esta configuración.

\begin{{table}}[htbp]\centering\small
\caption{{Prueba temporal en las 52 semanas de 2024.}}\label{{tab:prueba}}
\begin{{tabular}}{{lrr}}\toprule Salida evaluada&RMSE&MAE\\\midrule
\tableinput{{tabla_prueba.tex}}
\bottomrule\end{{tabular}}\end{{table}}

En el control sintético, la red obtiene RMSE de {fmt(synthetic['fit']['rmse'])} casos y tasas $({synthetic_params})$. Los errores relativos de $\beta_h$, $\beta_v$ y $\gamma$ son {errors}\%, respectivamente. La reintegración con esas tasas produce RMSE de {fmt(synthetic['ode_same_rates']['rmse'])}. La figura~\ref{{fig:control}} muestra el entrenamiento del ajuste real y la aproximación del control sintético. Este control separa el comportamiento numérico de la red de las incompatibilidades entre una serie real extensa y un sistema sin reinfección, estacionalidad ni cambios de notificación.

\begin{{figure*}}[t]\centering
\includegraphics[width=.9\textwidth]{{figuras/entrenamiento_control.pdf}}
\caption{{Izquierda: pérdida del ajuste completo, semilla 2026; cada fase usa su propio contador de pasos o evaluaciones. Derecha: incidencia sintética generada por el sistema y aproximación neuronal. El buen ajuste de incidencia convive con errores de recuperación de tasas.}}\label{{fig:control}}
\end{{figure*}}
'''
    comparison=RES/'comparacion_perdidas/resumen_agrupado.csv'
    if comparison.exists():
        groups=pd.read_csv(comparison).set_index(['observacion','condicion'])
        explicit=groups.loc[('incidencia','explicita'),'error_medio_pct']
        exact=groups.loc[('incidencia','exacta'),'error_medio_pct']
        text+=rf'''
\subsection{{Comparación de pérdidas en la PINN}}
Un segundo control sintético adapta la estructura de datos, condición inicial y residual diferencial de \cite{{ogueda2023}}. Se cruzan observación de cinco estados o solo incidencia con condición inicial penalizada o exacta, usando dos semillas por variante. Las ocho ejecuciones emplean red 3x64, 729 puntos, 5000 pasos de Adam y hasta 1500 iteraciones de L-BFGS. Se restaura el mejor estado de Adam antes del refinamiento. La pérdida es $L_d+10L_0+10L_f$: $L_0$ mide el error inicial, $L_f$ promedia la norma cuadrada del residual multiplicado por siete días y $L_d$ usa proporciones de estados o incidencia dividida por $\rho N_*$. El caso exacto anula $L_0$ por construcción.

Al observar todos los estados, el error relativo medio de las tres tasas queda por debajo de 0.04\% en ambas formulaciones, promediando las dos semillas. Con incidencia únicamente, alcanza {explicit:.2f}\% para condición penalizada y {exact:.2f}\% para condición exacta. La diferencia indica que cambiar la pérdida no basta para recuperar las tasas con información parcial bajo este presupuesto. Las tasas verdaderas solo se usan para generar y evaluar el control. Esta comparación no reentrena la serie real ni aísla el efecto del cambio de optimizador; las ocho ejecuciones y su verificación se documentan en la nota técnica adjunta.
'''
    (ART/'discusion_resultados.tex').write_text(text,encoding='utf-8')
    conclusions=rf'''La arquitectura implementada integra los cinco estados SIR--SI, la observación de incidencia y las ecuaciones diferenciales en un procedimiento reproducible. El anclaje inicial y las salidas por grupos garantizan las restricciones poblacionales. La red seleccionada, de tres capas de 64 neuronas, describe retrospectivamente las 417 semanas con RMSE de {fmt(a['fit']['rmse'])} casos en la primera semilla, pero ese ajuste no implica que sus tasas reproduzcan la trayectoria al resolver las ecuaciones.

La prueba de 2024 y la reintegración independiente delimitan el alcance del resultado: esta PINN funciona como aproximación retrospectiva flexible bajo una penalización dinámica, pero la configuración ejecutada no constituye un modelo predictivo validado ni una estimación epidemiológica identificada. Para series multianuales, el cumplimiento global de las ecuaciones debe evaluarse junto al error de datos. Ampliar el modelo con mecanismos que expliquen brotes recurrentes y estudiar el balance de pérdidas son extensiones justificadas por los resultados, manteniendo una evaluación temporal separada.'''
    (ART/'conclusiones.tex').write_text(conclusions,encoding='utf-8')
    (ART/'resultados.tex').write_text('% Cifras generadas por src.informe a partir de las ejecuciones.\n',encoding='utf-8')
    summary={'selected_architecture':chosen['config'],'retrospective':a['fit'],
             'ode_reintegration':a['ode_same_rates'],'test':temporal['test'],
             'synthetic':synthetic['fit'],'total_cases':167574,'weeks':417}
    (RES/'resumen.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')


if __name__=='__main__':
    build()
