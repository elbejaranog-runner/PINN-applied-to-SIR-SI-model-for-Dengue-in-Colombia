"""Informe del ensayo de refuerzo físico y del control de escala local."""
import json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

def main():
    root=Path('resultados/ensayo_mejora')
    records=json.loads((root/'comparacion.json').read_text(encoding='utf-8'))
    decision=json.loads((root/'decision.json').read_text(encoding='utf-8'))
    original=json.loads(Path('resultados/ajustes_completos.json').read_text(encoding='utf-8'))
    synthetic=json.loads((root/'sintetico_escala_local.json').read_text(encoding='utf-8'))
    rows=[]
    for r in original:
        rows.append({'variante':'Original','semilla':r['seed'],'rmse_pinn':r['fit']['rmse'],
                     'rmse_reintegracion':r['ode_same_rates']['rmse'],'discrepancia':r['pinn_ode_gap']['rmse']})
    for r in records:
        rows.append({'variante':f"Refuerzo físico {r['physics_weight']}",'semilla':r['seed'],
                     'rmse_pinn':r['fit']['rmse'],'rmse_reintegracion':r['reintegration']['rmse'],
                     'discrepancia':r['gap']['rmse']})
    pd.DataFrame(rows).to_csv(root/'resumen.csv',index=False)
    data=pd.read_csv(root/'sintetico_escala_local.csv')
    fig,ax=plt.subplots(figsize=(7,3))
    ax.plot(data.semana,data.sintetico,'o',ms=3,label='Simulación de escala local')
    ax.plot(data.semana,data.pinn,label='PINN')
    ax.plot(data.semana,data.reintegracion,'--',label='Verificación con tasas PINN')
    ax.set(xlabel='Semana',ylabel='Casos simulados / semana')
    ax.legend(frameon=False,fontsize=8); fig.tight_layout()
    fig.savefig(root/'control_local.png',dpi=180); fig.savefig(root/'control_local.pdf')
    plt.close(fig)
    outcome=('Se conserva la versión original: ninguna variante satisface el criterio en ambas semillas.'
             if decision['retain_original'] else
             'Pesos que satisfacen el criterio retrospectivo: '+str(decision['accepted_weights'])+'.')
    lines=['## Ensayo de refuerzo físico y escala del control sintético','',
           'El punto de retorno es el commit `93330a9`, marcado como `respaldo-pinn-antes-mejora`. '
           'Se continuó el entrenamiento desde los pesos originales con peso físico 10 o 100, '
           '600 pasos de Adam a 0,0001 y hasta 600 iteraciones de L-BFGS. '
           'Se mantuvieron la red, las ecuaciones, las condiciones iniciales y las 417 semanas.','',
           'El criterio previo exige, en ambas semillas, no aumentar el RMSE de la PINN y reducir '
           'tanto el RMSE de reintegración como la discrepancia entre ambas trayectorias. '
           'Este ensayo evalúa ajuste retrospectivo, no pronóstico.','',
           '| Variante | Semilla | RMSE PINN | RMSE reintegración | Discrepancia PINN–EDO |',
           '|---|---:|---:|---:|---:|']
    for r in rows:
        lines.append(f"| {r['variante']} | {r['semilla']} | {r['rmse_pinn']:.2f} | {r['rmse_reintegracion']:.2f} | {r['discrepancia']:.2f} |")
    lines+=['',outcome,'',
        'La decisión se limita a estas dos continuaciones del entrenamiento y al presupuesto fijado. '
        'No establece que otra parametrización o estrategia de optimización sea incapaz de mejorar la PINN.','',
        'La curva reintegrada de la figura 2 es una comprobación de las tasas estimadas por la PINN. '
        'Su discrepancia identifica una limitación de ese entrenamiento y esos parámetros; '
        'no permite concluir que las ecuaciones diferenciales sean inadecuadas para modelar epidemias. '
        'La capacidad de esta formulación concreta, con tasas constantes durante ocho años, requiere una evaluación propia.','',
        'El control original de 26 semanas es una prueba matemática sin calibración a la magnitud de Sivigila. '
        'Sus cientos de miles de casos semanales son simulados y no deben interpretarse como registros '
        'ni como un escenario validado para el Valle del Cauca.','',
        f"El control adicional usa 52 semanas, tasas conocidas (0,12; 0,20; 0,10) por día y la regla inicial "
        f"del modelo aplicada a 196 casos. Mantiene rho=0,20 y N=4.658.811; "
        f"produce {synthetic['synthetic_initial']:.2f} casos en la primera semana y un máximo de "
        f"{synthetic['synthetic_peak']:.2f} dentro de las 52 semanas, frente a {synthetic['observed_peak']:.0f} observados. "
        'El intervalo simulado representa una fase de crecimiento, no un ciclo epidémico completo. '
        'Esta compatibilidad de magnitud no equivale a validación epidemiológica. '
        'No se recortó ni reescaló la salida de la simulación.', '',
        f"En ese control, el RMSE de la PINN es {synthetic['fit']['rmse']:.2f} y el de la reintegración "
        f"es {synthetic['reintegration']['rmse']:.2f} casos semanales. "
        'Los errores relativos de beta_h, beta_v y gamma son, respectivamente, '+
        ', '.join(f'{100*x:.2f} %' for x in synthetic['relative_parameter_error'])+
        '; el ajuste de incidencia no implica recuperación exacta de tasas.','',
        'Para reproducir: `python -m src.ensayo_mejora`, `python -m src.verificar_ensayo` y '
        '`python -m src.informe_ensayo`. Los resultados se guardan en `resultados/ensayo_mejora`.']
    readme=Path('README.md'); text=readme.read_text(encoding='utf-8')
    marker='## Ensayo de refuerzo físico y escala del control sintético'
    if marker in text: text=text[:text.index(marker)].rstrip()
    readme.write_text(text.rstrip()+'\n\n'+'\n'.join(lines)+'\n',encoding='utf-8')
    print(pd.DataFrame(rows).to_string(index=False)); print(outcome)

if __name__=='__main__': main()
