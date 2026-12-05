"""Resume la comparación controlada y genera una nota técnica en plantilla UNAL."""
import json
import shutil
import subprocess
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from pypdf import PdfReader

ROOT=Path('resultados/comparacion_perdidas')


def main():
    results=json.loads((ROOT/'comparacion.json').read_text(encoding='utf-8'))
    assert len(results)==8
    rows=pd.read_csv(ROOT/'resumen.csv')
    labels={('estados','explicita'):'Estados / CI explícita',('estados','exacta'):'Estados / CI exacta',
            ('incidencia','explicita'):'Incidencia / CI explícita',('incidencia','exacta'):'Incidencia / CI exacta'}
    groups=list(labels)
    summary=[]
    for observation,mode in groups:
        part=rows[(rows.observacion==observation)&(rows.condicion_inicial==mode)]
        assert len(part)==2
        summary.append({'observacion':observation,'condicion':mode,
                        'error_medio_pct':part.error_parametros_pct.mean(),
                        'error_min_pct':part.error_parametros_pct.min(),
                        'error_max_pct':part.error_parametros_pct.max(),
                        'rmse_pinn':part.rmse_incidencia.mean(),
                        'rmse_edo':part.rmse_reintegracion.mean(),
                        'error_inicial_max':part.error_inicial.max()})
    agg=pd.DataFrame(summary)
    agg.to_csv(ROOT/'resumen_agrupado.csv',index=False)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False})
    fig,axes=plt.subplots(1,2,figsize=(10,3.15))
    colors=['#165a7b','#269b76','#165a7b','#269b76']
    for j,(observation,mode) in enumerate(groups):
        part=rows[(rows.observacion==observation)&(rows.condicion_inicial==mode)]
        for ax,col in [(axes[0],'error_parametros_pct'),(axes[1],'rmse_reintegracion')]:
            values=part[col].to_numpy()
            ax.scatter(j+np.array([-.07,.07]),values,color=colors[j],s=30,zorder=3)
            ax.plot([j-.18,j+.18],[values.mean()]*2,color=colors[j],lw=2)
    for ax in axes:
        ax.set_xticks(range(4),['Estados\nExplícita','Estados\nExacta','Incidencia\nExplícita','Incidencia\nExacta'])
        ax.grid(axis='y',alpha=.2)
        ax.set_yscale('log')
    axes[0].set_ylabel('Error relativo medio de tasas (%)')
    axes[1].set_ylabel('RMSE al reintegrar (casos semanales)')
    fig.tight_layout()
    fig.savefig(ROOT/'comparacion.pdf',bbox_inches='tight')
    fig.savefig(ROOT/'comparacion.png',dpi=180,bbox_inches='tight')
    plt.close(fig)
    shutil.copy2(ROOT/'comparacion.pdf','articulo/figuras/comparacion_perdidas.pdf')
    for r in results:
        assert np.isclose(r['lbfgs_start_loss'],r['adam_best_loss'],rtol=1e-12,atol=1e-14)
    own_states=agg[agg.observacion=='estados'].sort_values('error_medio_pct').iloc[0]
    own_incidence=agg[agg.observacion=='incidencia'].sort_values('error_medio_pct').iloc[0]
    table=[]
    for _,r in agg.iterrows():
        label=labels[(r.observacion,r.condicion)]
        table.append(f"{label} & {r.error_medio_pct:.3f} & {r.error_min_pct:.3f}--{r.error_max_pct:.3f} & {r.rmse_pinn:.2f} & {r.rmse_edo:.2f} \\\\")
    detail=[]
    for r in results:
        rates=' & '.join(f'{x:.5f}' for x in r['rates'])
        detail.append(f"{labels[(r['observation'],r['ic_mode'])]} & {r['seed']} & {rates} & {r['diagnostics']['initial_error']:.2e} \\\\")
    decision={'best_states_condition':own_states.condicion,'best_incidence_condition':own_incidence.condicion,
              'comparison_is_controlled_synthetic':True,'real_data_retrained':False,
              'lbfgs_restoration_verified_all_runs':True}
    (ROOT/'conclusion.json').write_text(json.dumps(decision,indent=2,ensure_ascii=False),encoding='utf-8')
    markdown=['## Resultados de la comparación controlada','',
              'La adaptación usa tres términos de pérdida y conserva las mismas ecuaciones SIR–SI. Las cifras siguientes son medias de dos semillas en datos sintéticos; no son resultados nuevos sobre Sivigila.','',
              '| Observación y condición inicial | Error medio de tasas (%) | RMSE PINN | RMSE al reintegrar |',
              '|---|---:|---:|---:|']
    for _,r in agg.iterrows():
        markdown.append(f"| {labels[(r.observacion,r.condicion)]} | {r.error_medio_pct:.3f} | {r.rmse_pinn:.2f} | {r.rmse_edo:.2f} |")
    markdown.extend(['','El RMSE está expresado en casos semanales. El error de tasas promedia los errores relativos absolutos de beta_h, beta_v y gamma. Los rangos entre semillas y las tasas de cada ejecución se incluyen en la nota técnica `entrega/Comparacion_perdidas_PINN.pdf`.','',
                     'Las ocho ejecuciones restauran los mejores pesos de Adam antes de L-BFGS. El control conserva X0, rho y la población como cantidades conocidas. Los casos reales mantienen la incertidumbre sobre esas cantidades y requieren una evaluación separada.'])
    readme=Path('README.md')
    content=readme.read_text(encoding='utf-8')
    start='<!-- COMPARACION_INICIO -->'
    end='<!-- COMPARACION_FIN -->'
    block=start+'\n'+'\n'.join(markdown)+'\n'+end
    if start in content:
        a=content.index(start)
        b=content.index(end,a)+len(end)
        content=content[:a]+block+content[b:]
    else:
        content=content.replace('## Resultados e interpretación',block+'\n\n## Resultados e interpretación del experimento original')
    readme.write_text(content,encoding='utf-8')
    text=r'''\documentclass[letterpaper,11pt,twoside]{article-unal}
\usepackage[T1]{fontenc}
\usepackage{lmodern,amsmath,booktabs,stfloats}
\usepackage[colorlinks=true,urlcolor=blue]{hyperref}
\pgfplotsset{compat=1.18}
\clubpenalty=10000\widowpenalty=10000
\setlength{\emergencystretch}{2em}
\AtBeginDocument{\renewcommand{\tablename}{Tabla}\decimalpoint}
\fancyfoot[L]{\footnotesize Inteligencia Artificial · Comparación controlada}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[R]{\thepage}\fancyfoot[L]{\footnotesize Inteligencia Artificial · Comparación controlada}\renewcommand{\footrulewidth}{0.5pt}}
\title{Pérdida diferencial y condiciones iniciales en una PINN SIR--SI}
\author{\authorname{Elián Steven Bejarano González y Johan Sebastian Sosa Amado}
\affiliation{Universidad Nacional de Colombia · Inteligencia Artificial}
\affiliation{Profesor Darwin Eduardo Martinez Riano, Ph. D.}}
\abstract{Se compara una adaptación de la pérdida de Ogueda-Oliva, Martínez-Salinas y colaboradores con una arquitectura que impone exactamente la condición inicial. El experimento utiliza un único sistema determinista SIR--SI y cruza dos tipos de observación: los cinco estados o únicamente incidencia semanal. Las cuatro variantes comparten arquitectura, tasas iniciales, discretización, pesos y presupuesto de entrenamiento, y se repiten con dos semillas. Se corrige la transición entre Adam y L-BFGS mediante restauración de los mejores pesos. La evaluación utiliza tanto la recuperación de tasas conocidas como la reintegración independiente del sistema, para distinguir ajuste de observaciones y consistencia dinámica. Los resultados son un control sintético de la formulación y no una nueva evaluación predictiva de los datos del Valle del Cauca.}
\keywords{PINN, SIR--SI, Función de Pérdida, Condiciones Iniciales, Identificación de Parámetros}
\begin{document}\maketitle
\section{Diseño de la comparación}
Ogueda-Oliva, Martínez-Salinas y colaboradores (2023, pp. 26--27) combinan pérdidas de datos, ecuaciones y condición inicial. Aquí se adapta esa estructura a cinco estados SIR--SI. Se mantienen positividad y conservación mediante dos funciones softmax en todas las variantes; por ello el experimento no es una réplica literal de su arquitectura SIRD con movilidad.

Se generan 26 semanas sin ruido con DOP853, tasas $(0.35,0.45,0.10)$ día$^{-1}$ y estado inicial $(0.98,0.01,0.01,0.95,0.05)$. La mortalidad vectorial es 0.10 día$^{-1}$, $\rho=0.20$ y $N_*=4\,658\,811$. El conjunto de estados contiene los cinco compartimientos en los 26 extremos semanales; la otra observación contiene solo 26 incidencias integradas. Las tasas verdaderas sirven para generar y evaluar los datos, no se introducen como valores objetivo en la pérdida.

Cada variante utiliza tres capas de 64 neuronas con tanh, entrada $2t/182-1$ y cinco salidas. En el caso explícito, $z(t)=\log X_0+\mathrm{MLP}(t)$; en el exacto, $z(t)=\log X_0+[t/(7+t)]\mathrm{MLP}(t)$. Después se aplica softmax a los grupos humano y vectorial. Esta transformación es parte de la comparación: no cambia el número de parámetros, pero sí la representación de la condición inicial.

\section{Pérdidas y optimización}
Las proporciones ya son adimensionales. El residual $r=d\widehat X/dt-f(\widehat X,\theta)$ se multiplica por siete días para trabajar en escala semanal. Se fijan de antemano pesos $(\omega_d,\omega_0,\omega_f)=(1,10,10)$, una combinación de los valores explorados en el antecedente:
\begin{align*}
L_f&=\frac1M\sum_{j=1}^{M}\|7r(t_j)\|_2^2,\\
L_0&=\|\widehat X(0)-X_0\|_2^2,\\
L&=L_d+10L_0+10L_f.
\end{align*}
Para los estados, $L_d$ es el promedio temporal de la suma de errores cuadrados de los cinco compartimientos. Para incidencia, es el promedio de $[(\widehat y_k-y_k)/(\rho N_*)]^2$, con $\widehat y_k=\rho N_*\int\beta_h\widehat S_h\widehat I_v\,dt$. No se añaden observaciones de estados latentes al experimento de incidencia. En la variante exacta, $L_0$ se anula por construcción. Las pérdidas numéricas de los dos tipos de observación no se comparan como si fueran la misma métrica.

Se emplean 729 puntos de colocación, cuadratura semanal de cinco nodos y precisión de 64 bits. Las tasas parten de $(0.15,0.20,1/7)$; las cotas son $\beta_h,\beta_v\in[0.02,1]$ y $\gamma\in[0.025,0.5]$. Adam ejecuta 5000 pasos desde tasa de aprendizaje 0.001, reducida a la mitad cada 1000 pasos. Se conserva el mejor estado en cada evaluación y se restaura antes de hasta 1500 iteraciones de L-BFGS. Se ejecutan las semillas 2026 y 2027. Todas las ejecuciones tienen el mismo presupuesto; no se alargan selectivamente según su resultado.

\section{Resultados}
La tabla~\ref{tab:principal} resume ambas semillas. El error paramétrico es el promedio de $100|\widehat\theta_i-\theta_i|/\theta_i$ sobre las tres tasas; la columna central muestra su mínimo y máximo entre semillas. El RMSE de reintegración usa las tasas aprendidas y la condición inicial verdadera, lo que permite comparar todas las variantes con el mismo problema de valor inicial.
\begin{table*}[t]\centering\small
\caption{Comparación sintética. Medias de dos semillas; errores de incidencia en casos por semana.}\label{tab:principal}
\begin{tabular}{lrrrr}\toprule Variante&Error tasas (\%)&Mín.--máx. (\%)&RMSE PINN&RMSE EDO\\\midrule
'''+'\n'.join(table)+r'''
\bottomrule\end{tabular}\end{table*}
\begin{figure*}[t]\centering
\includegraphics[width=.95\textwidth]{figuras/comparacion_perdidas.pdf}
\caption{Cada punto representa una semilla y cada segmento horizontal su media. Ambos ejes verticales son logarítmicos. Se comparan recuperación de tasas y error de la solución reintegrada.}\label{fig:comparacion}
\end{figure*}
'''+rf'''
Al observar todos los estados, la menor media del error paramétrico se obtuvo con condición inicial {own_states.condicion}: {own_states.error_medio_pct:.3f}\%. Con incidencia solamente, la menor media correspondió a la condición {own_incidence.condicion}: {own_incidence.error_medio_pct:.3f}\%. La figura~\ref{{fig:comparacion}} permite examinar también la dispersión entre las dos inicializaciones; estas dos ejecuciones no constituyen un intervalo de confianza.

La tabla~\ref{{tab:tasas}} conserva las tasas por ejecución y el error máximo absoluto de la condición inicial. En las cuatro variantes se comprobó que la pérdida al iniciar L-BFGS coincide con la mejor pérdida de Adam. La restauración corrige una decisión del entrenamiento anterior, pero esta comparación no aísla por separado su efecto respecto del nuevo escalado y calendario de aprendizaje.
\begin{{table*}}[t]\centering\footnotesize
\caption{{Tasas estimadas en día$^{{-1}}$ y error de la condición inicial en proporciones.}}\label{{tab:tasas}}
\begin{{tabular}}{{llrrrr}}\toprule Variante&Semilla&$\beta_h$&$\beta_v$&$\gamma$&Error CI\\\midrule
'''+'\n'.join(detail)+r'''
\bottomrule\end{tabular}\end{table*}

\section{Alcance y conclusión}
La comparación permite elegir una formulación para continuar los ensayos sin cambiar las ecuaciones deterministas. Una pérdida con tres términos no garantiza por sí misma recuperación de parámetros: importan su escala, la forma de imponer el estado inicial, la información observada y la estabilidad del entrenamiento. Los resultados de estados completos describen una situación más informativa que los registros de Sivigila. La comparación de incidencia es la que aproxima la disponibilidad de datos reales, aunque aquí el estado inicial y la fracción de notificación son conocidos y no existe ruido.

Estos experimentos no reentrenan la serie de 2017--2024. Sus resultados se conservan separados del análisis multianual anterior para no atribuir a los datos reales mejoras medidas únicamente en simulación. La siguiente aplicación debe verificar simultáneamente ajuste de incidencia y concordancia con la solución integrada, manteniendo la separación temporal.

\section{Referencia}
\small Ogueda-Oliva, A. G., Martínez-Salinas, E. J., Arunachalam, V. y Seshaiyer, P. (2023). Machine Learning for Predicting the Dynamics of Infectious Diseases during Travel through Physics Informed Neural Networks. \textit{Journal of Machine Learning for Modeling and Computing}, 4(3), 17--35.
\end{document}
'''
    tex=Path('articulo/comparacion_perdidas.tex')
    tex.write_text(text,encoding='utf-8')
    for _ in range(2):
        process=subprocess.run(['pdflatex','-interaction=nonstopmode','-halt-on-error',tex.name],cwd='articulo',capture_output=True,text=True,errors='replace')
        if process.returncode:
            raise RuntimeError(process.stdout[-5000:])
    pdf=Path('articulo/comparacion_perdidas.pdf')
    assert len(PdfReader(pdf).pages)<=6
    shutil.copy2(pdf,'entrega/Comparacion_perdidas_PINN.pdf')
    print(agg.to_string(index=False))


if __name__=='__main__':
    main()
