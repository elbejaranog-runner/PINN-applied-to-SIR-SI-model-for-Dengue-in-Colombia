"""Comparación controlada de condiciones iniciales y observaciones sintéticas.

Adapta los tres términos del artículo de Ogueda-Oliva et al. (2023) a SIR-SI.
Las tasas verdaderas se usan para generar datos y evaluar, nunca en la pérdida.
"""
import argparse
import copy
import hashlib
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from .modelo import solve,metrics,RHO,N_REF
from .pinn import StatePINN,physics_diagnostics

ROOT=Path('resultados/comparacion_perdidas')
X0=np.array([.98,.01,.01,.95,.05])
TRUTH=np.array([.35,.45,.10])
WEEKS=26


class ComparisonPINN(StatePINN):
    def __init__(self, x0, horizon, width=64, depth=3, ic_mode='exacta'):
        super().__init__(x0,horizon,width,depth)
        if ic_mode not in ('exacta','explicita'):
            raise ValueError(ic_mode)
        self.ic_mode=ic_mode

    def forward(self,t):
        gate=t/(7+t) if self.ic_mode=='exacta' else torch.ones_like(t)
        z=self.log_x0+gate*self.network(2*t/self.horizon-1)
        return torch.cat((torch.softmax(z[:,:3],dim=1),torch.softmax(z[:,3:],dim=1)),dim=1)


def loss_terms(model, times, observed, incidence, observation, collocation):
    if observation=='estados':
        data=(model(times)-observed).square().sum(1).mean()
    elif observation=='incidencia':
        data=((model.weekly(len(incidence))-incidence)/(RHO*N_REF)).square().mean()
    else:
        raise ValueError(observation)
    initial=(model(torch.zeros((1,1)))[0]-torch.exp(model.log_x0)).square().sum()
    physics=(7*model.residual(collocation)).square().sum(1).mean()
    return data,initial,physics


def fit(observation,ic_mode,seed,adam_steps=5000,lbfgs_steps=1500):
    torch.manual_seed(seed)
    np.random.seed(seed)
    case_id=f'{observation}_{ic_mode}_{seed}'
    start=time.perf_counter()
    incidence,truth_states=solve(TRUTH,X0,WEEKS,rtol=1e-10,atol=1e-13)
    times=torch.tensor((7*np.arange(1,WEEKS+1)).reshape(-1,1),dtype=torch.float64)
    observed=torch.tensor(truth_states[1:])
    target=torch.tensor(incidence)
    collocation=torch.linspace(0,7*WEEKS,729).reshape(-1,1)
    model=ComparisonPINN(X0,7*WEEKS,ic_mode=ic_mode)
    weights={'data':1.,'initial':10.,'physics':10.}
    history=[]
    best={'loss':float('inf'),'state':None}

    def objective():
        d,i,f=loss_terms(model,times,observed,target,observation,collocation)
        return weights['data']*d+weights['initial']*i+weights['physics']*f,d,i,f

    def remember(loss):
        value=float(loss.detach())
        if not np.isfinite(value):
            raise FloatingPointError(case_id)
        if value<best['loss']:
            best.update(loss=value,state=copy.deepcopy(model.state_dict()))

    def record(step,phase,loss,d,i,f,lr=None):
        history.append({'step':step,'phase':phase,'loss':float(loss.detach()),
                        'data':float(d.detach()),'initial':float(i.detach()),
                        'physics':float(f.detach()),'lr':lr})

    adam=torch.optim.Adam(model.parameters(),lr=.001)
    scheduler=torch.optim.lr_scheduler.StepLR(adam,step_size=1000,gamma=.5)
    for step in range(adam_steps):
        adam.zero_grad()
        loss,d,i,f=objective()
        remember(loss)
        if step%100==0:
            record(step,'Adam',loss,d,i,f,adam.param_groups[0]['lr'])
        loss.backward()
        adam.step()
        scheduler.step()
        if (step+1)%1000==0:
            print(case_id,'Adam',step+1,float(loss.detach()),flush=True)
    loss,d,i,f=objective()
    remember(loss)
    record(adam_steps,'Adam',loss,d,i,f,adam.param_groups[0]['lr'])
    adam_end=float(loss.detach())
    model.load_state_dict(best['state'])
    loss,d,i,f=objective()
    lbfgs_start=float(loss.detach())
    assert np.isclose(lbfgs_start,best['loss'],rtol=1e-12,atol=1e-14)
    adam_best=best['loss']
    evaluations=0
    optimizer=torch.optim.LBFGS(model.parameters(),max_iter=lbfgs_steps,
                                max_eval=2*lbfgs_steps,history_size=50,
                                line_search_fn='strong_wolfe',tolerance_grad=1e-9,
                                tolerance_change=1e-13)
    def closure():
        nonlocal evaluations
        optimizer.zero_grad()
        loss,d,i,f=objective()
        remember(loss)
        record(evaluations,'L-BFGS',loss,d,i,f)
        loss.backward()
        evaluations+=1
        return loss
    optimizer.step(closure)
    loss,d,i,f=objective()
    remember(loss)
    model.load_state_dict(best['state'])
    loss,d,i,f=objective()
    gradients=torch.autograd.grad(loss,tuple(model.parameters()))
    with torch.no_grad():
        predicted=model.weekly(WEEKS).numpy()
        neural_states=model(torch.tensor((7*np.arange(WEEKS+1)).reshape(-1,1),dtype=torch.float64)).numpy()
        rates=model.rates().numpy()
    reintegrated,ode_states=solve(rates,X0,WEEKS,rtol=1e-10,atol=1e-13)
    # La segunda integración separa error de tasas de error en la condición inicial.
    own_initial,_=solve(rates,neural_states[0],WEEKS,rtol=1e-10,atol=1e-13)
    error=np.abs(rates-TRUTH)/TRUTH
    result={'id':case_id,'observation':observation,'ic_mode':ic_mode,'seed':seed,
            'rates':rates.tolist(),'relative_parameter_error':error.tolist(),
            'mean_parameter_error_percent':float(100*error.mean()),
            'max_parameter_error_percent':float(100*error.max()),
            'loss':float(loss.detach()),'data_loss':float(d.detach()),'initial_loss':float(i.detach()),
            'physics_loss':float(f.detach()),'seconds':time.perf_counter()-start,
            'adam_end_loss':adam_end,'adam_best_loss':adam_best,'lbfgs_start_loss':lbfgs_start,
            'lbfgs_evaluations':evaluations,'gradient_inf':max(g.abs().max().item() for g in gradients),
            'fit':metrics(incidence,predicted),'ode_true_initial':metrics(incidence,reintegrated),
            'ode_network_initial':metrics(incidence,own_initial),
            'neural_ode_gap_rmse':metrics(reintegrated,predicted)['rmse'],
            'state_rmse':float(np.sqrt(np.mean((neural_states-truth_states)**2))),
            'diagnostics':physics_diagnostics(model,7*WEEKS),
            'config':{'depth':3,'width':64,'adam_steps':adam_steps,'lbfgs_steps':lbfgs_steps,
                      'initial_lr':.001,'lr_step':1000,'lr_factor':.5,'weights':weights,
                      'collocation':729,'time_scale_days':7,'observation_times':26},
            'truth':TRUTH.tolist(),'x0':X0.tolist(),'source':'Adaptación controlada; no réplica literal del artículo'}
    ROOT.mkdir(parents=True,exist_ok=True)
    (ROOT/(case_id+'.json')).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    pd.DataFrame(history).to_csv(ROOT/(case_id+'_historia.csv'),index=False)
    pd.DataFrame({'semana':np.arange(1,WEEKS+1),'verdad':incidence,'pinn':predicted,
                  'edo_ci_verdadera':reintegrated,'edo_ci_red':own_initial}).to_csv(ROOT/(case_id+'_predicciones.csv'),index=False)
    states=pd.DataFrame(neural_states,columns=['Sh','Ih','Rh','Sv','Iv'])
    states.insert(0,'dia',7*np.arange(WEEKS+1))
    states.to_csv(ROOT/(case_id+'_estados.csv'),index=False)
    torch.save({'state_dict':model.state_dict(),'result':result},ROOT/(case_id+'.pt'))
    print(case_id,'FIN',result['mean_parameter_error_percent'],result['ode_true_initial']['rmse'],flush=True)
    return result


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--adam',type=int,default=5000)
    parser.add_argument('--lbfgs',type=int,default=1500)
    parser.add_argument('--semillas',nargs='+',type=int,default=[2026,2027])
    parser.add_argument('--reanudar',action='store_true')
    parser.add_argument('--grupo',choices=['todos','estados','incidencia'],default='todos')
    args=parser.parse_args()
    ROOT.mkdir(parents=True,exist_ok=True)
    results=[]
    observations=['estados','incidencia'] if args.grupo=='todos' else [args.grupo]
    suffix='' if args.grupo=='todos' else '_'+args.grupo
    for observation in observations:
        for seed in args.semillas:
            for mode in ['explicita','exacta']:
                path=ROOT/f'{observation}_{mode}_{seed}.json'
                if args.reanudar and path.exists():
                    r=json.loads(path.read_text(encoding='utf-8'))
                    assert r['config']['adam_steps']==args.adam and r['config']['lbfgs_steps']==args.lbfgs
                else:
                    r=fit(observation,mode,seed,args.adam,args.lbfgs)
                results.append(r)
                (ROOT/f'comparacion{suffix}.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
    rows=[]
    for r in results:
        rows.append({'observacion':r['observation'],'condicion_inicial':r['ic_mode'],'semilla':r['seed'],
                     'error_parametros_pct':r['mean_parameter_error_percent'],
                     'error_gamma_pct':100*r['relative_parameter_error'][2],
                     'rmse_incidencia':r['fit']['rmse'],'rmse_reintegracion':r['ode_true_initial']['rmse'],
                     'error_inicial':r['diagnostics']['initial_error'],
                     'residual_diario':r['diagnostics']['residual_rmse_overall'],
                     'segundos':r['seconds']})
    pd.DataFrame(rows).to_csv(ROOT/f'resumen{suffix}.csv',index=False)
    provenance={'torch':torch.__version__,'numpy':np.__version__,'cpu_threads':torch.get_num_threads(),
                'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'selection':'No se selecciona por ajuste de datos reales ni se consulta 2024'}
    (ROOT/f'procedencia{suffix}.json').write_text(json.dumps(provenance,indent=2),encoding='utf-8')
    print('Comparación completa',flush=True)


if __name__=='__main__':
    main()
