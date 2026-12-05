"""Selección temporal, ajuste de todos los años y control sintético."""
import argparse
import json
import platform
import time
from pathlib import Path
import numpy as np
import pandas as pd
import scipy
import torch
from .modelo import initial_state,solve,metrics,LOW,HIGH,N_REF,RHO
from .pinn_original import train,predict,physics_diagnostics


def save_json(path,value):
    Path(path).write_text(json.dumps(value,indent=2,ensure_ascii=False),encoding='utf-8')


def run(output='resultados',adam_steps=2500,lbfgs_steps=500):
    out=Path(output)
    out.mkdir(exist_ok=True,parents=True)
    frame=pd.read_csv('datos/serie_semanal.csv')
    y=frame.casos.to_numpy(dtype=float)
    ntrain=int((frame.particion=='entrenamiento').sum())
    nval=int((frame.particion=='validacion').sum())
    stop=ntrain+nval
    x0=initial_state(y[0])
    common={'adam_steps':adam_steps,'lbfgs_steps':lbfgs_steps,'lr':.003,'data_weight':100.}
    configs=[dict(common,name='2x32',depth=2,width=32,physics_weight=1.),
             dict(common,name='3x32',depth=3,width=32,physics_weight=1.),
             dict(common,name='3x64',depth=3,width=64,physics_weight=1.),
             dict(common,name='3x32_fisica10',depth=3,width=32,physics_weight=10.)]
    selection=[]
    for config in configs:
        print('Arquitectura',config['name'],flush=True)
        model,info,history=train(y[:ntrain],x0,config,output=out/('seleccion_'+config['name']))
        prediction=predict(model,stop)
        info['train']=metrics(y[:ntrain],prediction[:ntrain])
        info['validation']=metrics(y[ntrain:stop],prediction[ntrain:stop])
        info['diagnostics']=physics_diagnostics(model,7*ntrain)
        info['name']=config['name']
        selection.append(info)
        pd.DataFrame(history).to_csv(out/('historia_'+config['name']+'.csv'),index=False)
        save_json(out/'seleccion.json',selection)
        print('Validación',info['validation'],flush=True)
    chosen=min(selection,key=lambda x:x['validation']['rmse'])
    config=chosen['config']
    save_json(out/'configuracion_elegida.json',config)
    print('Evaluación temporal con arquitectura',config['name'],flush=True)
    # Se reentrena con entrenamiento y validación; 2024 permanece excluido.
    temporal,info,hist=train(y[:stop],x0,config,output=out/'pinn_temporal')
    temporal_pred=predict(temporal,len(y))
    ode_pinn,_=solve(temporal.rates().detach().numpy(),x0,len(y))
    temporal_result={'selected':config['name'],'split':{'train':ntrain,'validation':nval,'test':len(y)-stop},
                     'pinn':info,
                     'test':{name:metrics(y[stop:],pred[stop:]) for name,pred in
                             [('PINN',temporal_pred),('EDO_tasas_PINN',ode_pinn)]},
                     'diagnostics_training':physics_diagnostics(temporal,7*stop),
                     'diagnostics_full':physics_diagnostics(temporal,7*len(y))}
    save_json(out/'evaluacion_temporal.json',temporal_result)
    pd.DataFrame(hist).to_csv(out/'historia_temporal.csv',index=False)
    predictions=frame.copy()
    predictions['pinn_temporal']=temporal_pred
    predictions['edo_tasas_pinn_temporal']=ode_pinn
    predictions.to_csv(out/'predicciones_temporales.csv',index=False)
    all_results=[]
    all_predictions=frame.copy()
    for seed in [2026,2027]:
        print('Ajuste completo; semilla',seed,flush=True)
        model,info,history=train(y,x0,config,seed=seed,output=out/f'pinn_completa_{seed}')
        pred=predict(model,len(y))
        ode,states=solve(model.rates().detach().numpy(),x0,len(y))
        info['fit']=metrics(y,pred)
        info['ode_same_rates']=metrics(y,ode)
        info['pinn_ode_gap']=metrics(ode,pred)
        info['diagnostics']=physics_diagnostics(model,7*len(y))
        all_results.append(info)
        all_predictions[f'pinn_{seed}']=pred
        all_predictions[f'edo_tasas_pinn_{seed}']=ode
        pd.DataFrame(history).to_csv(out/f'historia_completa_{seed}.csv',index=False)
        save_json(out/'ajustes_completos.json',all_results)
    all_predictions.to_csv(out/'predicciones_completas.csv',index=False)
    print('Control sintético',flush=True)
    truth=np.array([.35,.45,.10])
    synthetic_x0=np.array([.98,.01,.01,.95,.05])
    synthetic,states=solve(truth,synthetic_x0,26)
    synthetic_config=dict(config,physics_weight=10.,collocation=729)
    model,info,history=train(synthetic,synthetic_x0,synthetic_config,output=out/'sintetico')
    pred=predict(model,26)
    info['truth']=truth.tolist()
    info['relative_parameter_error']=(np.abs(np.array(info['rates'])-truth)/truth).tolist()
    info['fit']=metrics(synthetic,pred)
    info['diagnostics']=physics_diagnostics(model,182)
    ode,_=solve(info['rates'],synthetic_x0,26)
    info['ode_same_rates']=metrics(synthetic,ode)
    save_json(out/'sintetico.json',info)
    pd.DataFrame({'semana':np.arange(1,27),'verdad':synthetic,'pinn':pred,'edo_tasas_pinn':ode}).to_csv(out/'sintetico.csv',index=False)
    pd.DataFrame(history).to_csv(out/'historia_sintetico.csv',index=False)
    save_json(out/'entorno.json',{'python':platform.python_version(),'torch':torch.__version__,
              'numpy':np.__version__,'scipy':scipy.__version__,'pandas':pd.__version__,
              'platform':platform.platform(),'threads':torch.get_num_threads(),'dtype':'float64',
              'rho':RHO,'N_reference':N_REF,'initial_state':x0.tolist()})
    print('Experimentos terminados',flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--salida',default='resultados')
    parser.add_argument('--adam',type=int,default=2500)
    parser.add_argument('--lbfgs',type=int,default=500)
    args=parser.parse_args()
    run(args.salida,args.adam,args.lbfgs)
