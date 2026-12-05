"""Figuras publicables a partir de resultados guardados, sin reentrenamiento."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

OUT=Path('articulo/figuras')
OUT.mkdir(exist_ok=True,parents=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,
                     'axes.spines.top':False,'axes.spines.right':False,
                     'axes.grid':True,'grid.alpha':.16,'savefig.bbox':'tight'})
COLORS=['#007f56','#1662a0','#c56d27','#9b3b5a']


def save(fig,name):
    fig.savefig(OUT/(name+'.pdf'))
    fig.savefig(OUT/(name+'.png'),dpi=180)
    plt.close(fig)


def architecture():
    fig,ax=plt.subplots(figsize=(10.8,2.65))
    ax.set(xlim=(0,10.8),ylim=(-.12,2.65))
    ax.axis('off')
    def box(x,y,w,h,text,color='#eef5f1'):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.06',
                                   facecolor=color,edgecolor='#436253',linewidth=1))
        ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=9)
    def arrow(a,b):
        ax.annotate('',xy=b,xytext=a,arrowprops={'arrowstyle':'->','color':'#46564e','lw':1.3})
    box(.1,1.1,1.15,.8,'Tiempo $t$\n'+r'$\tau=2t/T-1$')
    box(1.65,1.1,1.55,.8,'MLP densa\n2 o 3 capas\n32 o 64 · tanh')
    box(3.6,1.1,2.05,.8,'Anclaje en $X_0$\nSoftmax humana\nSoftmax vectorial')
    box(6.15,1.65,2.2,.72,'Incidencia integrada\n5 nodos por semana')
    box(6.15,.45,2.2,.72,'Diferenciación automática\n'+r'$d\widehat X/dt-f(\widehat X,\theta)$')
    box(8.9,1.65,1.65,.72,'Casos observados\n'+r'$\mathcal{L}_d$', '#edf3fa')
    box(8.9,.45,1.65,.72,'Residual SIR–SI\n'+r'$\mathcal{L}_f$', '#edf3fa')
    box(3.6,.05,2.05,.55,r'Tasas acotadas $\theta(u)$','#fff2e5')
    for a,b in [((1.25,1.5),(1.65,1.5)),((3.2,1.5),(3.6,1.5)),
                 ((5.65,1.6),(6.15,1.98)),((5.65,1.25),(6.15,.8)),
                 ((8.35,2),(8.9,2)),((8.35,.8),(8.9,.8)),
                 ((5.65,.32),(6.15,.65))]:arrow(a,b)
    ax.text(5.4,2.55,'Estados positivos · Conservación exacta · Condición inicial exacta',ha='center',fontsize=10,fontweight='bold',color='#22563d')
    ax.text(8.4,.06,r'$\mathcal{L}=100\mathcal{L}_d+\lambda_f\mathcal{L}_f$'+' · Adam + L-BFGS',ha='center',fontsize=9)
    save(fig,'arquitectura')


def make_all():
    architecture()
    data=pd.read_csv('datos/serie_semanal.csv',parse_dates=['inicio'])
    fig,ax=plt.subplots(figsize=(7.2,2.45))
    ax.plot(data.inicio,data.casos,color='#37414b',lw=.95)
    for year,color,label in [(2023,'#ffddad','Validación'),(2024,'#cce3d6','Prueba')]:
        d=data[data.ano==year]
        ax.axvspan(d.inicio.min(),d.inicio.max(),color=color,alpha=.6,label=label)
    ax.set(ylabel='Casos semanales',xlabel='Año epidemiológico')
    ax.legend(frameon=False,ncol=2,fontsize=8)
    save(fig,'serie')
    full=pd.read_csv('resultados/predicciones_completas.csv',parse_dates=['inicio'])
    fig,axs=plt.subplots(2,1,figsize=(7.2,4.4),sharex=True)
    axs[0].plot(full.inicio,full.casos,color='#49515a',lw=.9,label='Sivigila')
    axs[0].plot(full.inicio,full.pinn_2026,color=COLORS[0],lw=1.15,label='PINN; semilla 2026')
    axs[0].set(ylabel='Casos / semana',title='a) Ajuste retrospectivo: 2017–2024')
    axs[0].legend(frameon=False,ncol=3,fontsize=8,loc='upper left')
    axs[1].plot(full.inicio,full.pinn_2026,color=COLORS[0],lw=1.15,label='Salida de la PINN')
    axs[1].plot(full.inicio,full.edo_tasas_pinn_2026,color=COLORS[2],lw=1.1,label='EDO con tasas PINN (verificación)')
    axs[1].set(ylabel='Casos / semana',title='b) Reintegración independiente de las tasas aprendidas',xlabel='Año')
    axs[1].legend(frameon=False,fontsize=8)
    fig.tight_layout()
    save(fig,'ajuste_completo')
    temporal=pd.read_csv('resultados/predicciones_temporales.csv',parse_dates=['inicio'])
    temporal=temporal[temporal.ano>=2023]
    fig,ax=plt.subplots(figsize=(7.2,2.4))
    ax.plot(temporal.inicio,temporal.casos,color='#49515a',label='Sivigila')
    for col,label,color in [('pinn_temporal','PINN',COLORS[0])]:
        subset=temporal
        ax.plot(subset.inicio,subset[col],label=label,color=color,lw=1.15)
    ax.axvline(pd.to_datetime('2023-12-31'),ls='--',color='gray',lw=.8)
    ax.set(ylabel='Casos / semana',xlabel='Fecha',title='Prueba temporal en 2024; línea discontinua: inicio de la prueba')
    ax.legend(frameon=False,ncol=4,fontsize=8)
    save(fig,'prueba_temporal')
    h=pd.read_csv('resultados/historia_completa_2026.csv')
    fig,axs=plt.subplots(1,2,figsize=(7.2,2.3))
    for phase in ['Adam','L-BFGS']:
        p=h[h.phase==phase]
        axs[0].semilogy(p.step,p.loss,label=phase,lw=1.1)
    axs[0].set(xlabel='Paso / evaluación de cada fase',ylabel='Pérdida total')
    axs[0].legend(frameon=False,fontsize=8)
    synthetic=pd.read_csv('resultados/sintetico.csv')
    axs[1].plot(synthetic.semana,synthetic.verdad,'o',ms=2.5,color='#49515a',label='Control sintético')
    axs[1].plot(synthetic.semana,synthetic.pinn,color=COLORS[0],label='PINN')
    axs[1].set(xlabel='Semana',ylabel='Casos simulados / semana',title='Control matemático; no son datos de Sivigila')
    axs[1].title.set_fontsize(8)
    axs[1].legend(frameon=False,fontsize=8)
    fig.tight_layout()
    save(fig,'entrenamiento_control')


if __name__=='__main__':
    import sys
    architecture() if '--arquitectura' in sys.argv else make_all()
