"""Figuras vectoriales del póster, construidas con resultados guardados."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

OUT=Path('poster/figuras')
NAVY='#0b2052'; TEAL='#00a0aa'; PALE='#eaf6fc'; GREEN='#007f56'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':15,'text.color':NAVY,
                         'axes.labelcolor':NAVY,'axes.spines.top':False,'axes.spines.right':False})
    fig,ax=plt.subplots(figsize=(20,6.1))
    ax.set(xlim=(0,20),ylim=(0,6.1)); ax.axis('off')
    def box(x,y,w,h,text,fc=PALE,fs=16):
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.12',facecolor=fc,edgecolor=TEAL,lw=1.4))
        ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fs,linespacing=1.5)
    def arrow(a,b,color=NAVY):
        ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',lw=1.8,color=color,mutation_scale=18))
    box(.2,2.6,2.3,1.4,'01  ENTRADA\nTiempo $t$\n'+r'$\tau=2t/T-1$')
    ax.text(6,5.65,'02  RED DENSA · 3 CAPAS × 64',ha='center',weight='bold',fontsize=19)
    for x in [4.2,6,7.8]:
        for y in [2.55,3.05,3.55,4.05,4.55]:
            ax.add_patch(Circle((x,y),.13,facecolor=TEAL,edgecolor='white',lw=1,zorder=3))
        ax.text(x,2.1,'64',ha='center',fontsize=17,weight='bold')
    for xa,xb in [(4.2,6),(6,7.8)]:
        for ya in np.arange(2.55,4.56,.5):
            for yb in np.arange(2.55,4.56,.5): ax.plot([xa,xb],[ya,yb],color=TEAL,alpha=.22,lw=.6,zorder=1)
    ax.text(6,1.55,'tanh · 8.773 pesos y sesgos',ha='center',fontsize=17)
    box(9.2,2.55,3.2,1.9,'03  CINCO ESTADOS\n'+r'$S_h,\ I_h,\ R_h$'+'\n'+r'$S_v,\ I_v$',fs=18)
    ax.text(10.8,1.8,'Anclaje inicial + dos softmax',ha='center',fontsize=14)
    box(14,3.6,5.5,1.35,'04  OBSERVACIÓN\nIncidencia integrada por semana',fs=17)
    box(14,1.45,5.5,1.35,'05  FÍSICA\nDerivadas automáticas\n− sistema SIR–SI',fs=15)
    for a,b in [((2.65,3.3),(3.95,3.3)),((8.05,3.3),(9.03,3.3)),
                ((12.55,3.9),(13.82,4.25)),((12.55,2.95),(13.82,2.15))]: arrow(a,b)
    box(3.25,.15,9.3,.72,'Tasas entrenables: '+r'$\beta_h,\ \beta_v,\ \gamma$'+'   ·   positivas y acotadas',fc='#eef7f1',fs=17)
    ax.text(16.8,.5,r'$\mathcal{L}=100\mathcal{L}_d+\lambda_f\mathcal{L}_f$',ha='center',fontsize=23,weight='bold')
    arrow((16.8,1.3),(16.8,.88),TEAL)
    fig.savefig(OUT/'arquitectura.pdf',bbox_inches='tight'); plt.close(fig)

    data=pd.read_csv('resultados/predicciones_completas.csv',parse_dates=['inicio'])
    fig,ax=plt.subplots(figsize=(10,4.5))
    ax.plot(data.inicio,data.casos,color=NAVY,lw=1.8,label='Sivigila')
    ax.plot(data.inicio,data.pinn_2026,color=GREEN,lw=2,label='PINN')
    ax.set(ylabel='Casos por semana',xlabel='Año',ylim=(0,3400))
    ax.grid(axis='y',alpha=.15); ax.legend(frameon=False,ncol=2,loc='upper left')
    fig.tight_layout(); fig.savefig(OUT/'ajuste.pdf'); plt.close(fig)

    fig,ax=plt.subplots(figsize=(10,4))
    ax.set(xlim=(0,10),ylim=(0,4)); ax.axis('off')
    for x,y,label in [(1,3,'$S_h$'),(5,3,'$I_h$'),(9,3,'$R_h$'),(2.8,1,'$S_v$'),(7.2,1,'$I_v$')]:
        ax.add_patch(Circle((x,y),.48,facecolor=PALE,edgecolor=TEAL,lw=2))
        ax.text(x,y,label,ha='center',va='center',fontsize=26)
    for a,b,label,tx,ty in [((1.5,3),(4.5,3),r'$\beta_h S_h I_v$',3,3.55),
        ((5.5,3),(8.5,3),r'$\gamma I_h$',7,3.55),
        ((3.3,1.12),(6.7,1.12),r'$\beta_v S_v I_h$',5,1.65),
        ((6.7,.85),(3.3,.85),r'$\mu_v I_v$',5,.3)]:
        ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='-|>',lw=2,color=NAVY))
        ax.text(tx,ty,label,ha='center',fontsize=20)
    ax.text(.1,1,'Vectores',rotation=90,va='center',fontsize=14)
    ax.text(.1,3,'Humanos',rotation=90,va='center',fontsize=14)
    fig.tight_layout(); fig.savefig(OUT/'compartimientos.pdf'); plt.close(fig)

if __name__=='__main__': main()
