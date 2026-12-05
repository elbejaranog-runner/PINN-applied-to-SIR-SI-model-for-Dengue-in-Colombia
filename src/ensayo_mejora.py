"""Ensayo separado de refuerzo físico; no reemplaza los resultados publicados."""
import copy
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from .modelo import initial_state, solve, metrics
from .pinn import StatePINN, predict, physics_diagnostics, train

OUT=Path('resultados/ensayo_mejora')

def save(name, data):
    (OUT/name).write_text(json.dumps(data,indent=2,ensure_ascii=False),encoding='utf-8')

def refine(seed, weight, y):
    checkpoint=torch.load(f'resultados/pinn_completa_{seed}.pt',weights_only=False)
    net=StatePINN(checkpoint['x0'],checkpoint['horizon'],64,3)
    net.load_state_dict(checkpoint['state_dict'])
    t=torch.linspace(0,7*len(y),4*len(y)+1).reshape(-1,1)
    target=torch.tensor(y)
    scale=y.max()
    flow=checkpoint['info']['flow_scale']
    history=[]
    best=[float('inf'),None]
    def objective():
        d=((net.weekly(len(y))-target)/scale).square().mean()
        f=(net.residual(t)/flow).square().mean()
        loss=100*d+weight*f
        if loss.item()<best[0]: best[:]=[loss.item(),copy.deepcopy(net.state_dict())]
        history.append({'loss':loss.item(),'data':d.item(),'physics':f.item()})
        return loss
    optimizer=torch.optim.Adam(net.parameters(),lr=.0001)
    for step in range(600):
        optimizer.zero_grad(); loss=objective(); loss.backward(); optimizer.step()
    objective(); net.load_state_dict(best[1])
    optimizer=torch.optim.LBFGS(net.parameters(),max_iter=600,max_eval=900,
        history_size=50,line_search_fn='strong_wolfe',tolerance_grad=1e-9,tolerance_change=1e-12)
    def closure():
        optimizer.zero_grad(); loss=objective(); loss.backward(); return loss
    optimizer.step(closure); objective(); net.load_state_dict(best[1])
    pred=predict(net,len(y)); rates=net.rates().detach().numpy()
    ode,_=solve(rates,checkpoint['x0'],len(y))
    result={'seed':seed,'physics_weight':weight,'rates':rates.tolist(),
        'fit':metrics(y,pred),'reintegration':metrics(y,ode),'gap':metrics(ode,pred),
        'diagnostics':physics_diagnostics(net,7*len(y)),
        'config':{'warm_start':f'pinn_completa_{seed}.pt','adam_steps':600,'lr':.0001,
                  'lbfgs_steps':600,'data_weight':100,'collocation':len(t)}}
    name=f'fisica{weight}_{seed}'
    torch.save({'state_dict':net.state_dict(),'result':result},OUT/(name+'.pt'))
    pd.DataFrame({'casos':y,'pinn':pred,'reintegracion':ode}).to_csv(OUT/(name+'.csv'),index=False)
    pd.DataFrame(history).to_csv(OUT/(name+'_historia.csv'),index=False)
    save(name+'.json',result)
    print(name,result['fit']['rmse'],result['reintegration']['rmse'],flush=True)
    return result

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    y=pd.read_csv('datos/serie_semanal.csv').casos.to_numpy(dtype=float)
    save('protocolo.json',{'reference_commit':'93330a9740b988ce24eace08b2dadd0846ee4071',
        'weights':[10,100],'seeds':[2026,2027],
        'acceptance':'En ambas semillas: RMSE neuronal no mayor al original, menor RMSE reintegrado y menor discrepancia PINN-EDO.',
        'scope':'Ajuste retrospectivo; no se usa para afirmar mejora predictiva ni se cambia el modelo.'})
    results=[]
    for weight in [10,100]:
        for seed in [2026,2027]:
            p=OUT/f'fisica{weight}_{seed}.json'
            results.append(json.loads(p.read_text(encoding='utf-8')) if p.exists() else refine(seed,weight,y))
    old=json.loads(Path('resultados/ajustes_completos.json').read_text(encoding='utf-8'))
    for r in results:
        base=next(x for x in old if x['seed']==r['seed'])
        r['accepted']=(r['fit']['rmse']<=base['fit']['rmse'] and
                       r['reintegration']['rmse']<base['ode_same_rates']['rmse'] and
                       r['gap']['rmse']<base['pinn_ode_gap']['rmse'])
    save('comparacion.json',results)
    accepted=[w for w in [10,100] if all(r['accepted'] for r in results if r['physics_weight']==w)]
    save('decision.json',{'accepted_weights':accepted,'retain_original':not bool(accepted)})
    truth=np.array([.12,.20,.10]); x0=initial_state(y[0]); synthetic,_=solve(truth,x0,52)
    config={'width':64,'depth':3,'adam_steps':2500,'lbfgs_steps':500,'lr':.001,
            'data_weight':100,'physics_weight':10,'collocation':729}
    model,info,history=train(synthetic,x0,config,output=OUT/'sintetico_escala_local')
    pred=predict(model,52); ode,_=solve(info['rates'],x0,52)
    info.update(truth=truth.tolist(),x0=x0.tolist(),fit=metrics(synthetic,pred),
                reintegration=metrics(synthetic,ode),synthetic_peak=float(synthetic.max()),
                observed_peak=float(y.max()),synthetic_initial=float(synthetic[0]),
                relative_parameter_error=(abs(np.array(info['rates'])-truth)/truth).tolist())
    save('sintetico_escala_local.json',info)
    pd.DataFrame({'semana':np.arange(1,53),'sintetico':synthetic,'pinn':pred,'reintegracion':ode}).to_csv(OUT/'sintetico_escala_local.csv',index=False)
    pd.DataFrame(history).to_csv(OUT/'sintetico_escala_local_historia.csv',index=False)
    print('Ensayo completo',accepted,flush=True)

if __name__=='__main__': main()
