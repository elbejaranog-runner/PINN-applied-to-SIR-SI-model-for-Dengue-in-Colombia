"""Audita métricas, cuadratura e integración usando resultados guardados."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from .modelo import solve,metrics,N_REF,RHO
from .pinn import StatePINN


def main():
    data=pd.read_csv('datos/serie_semanal.csv')
    assert len(data)==417 and int(data.casos.sum())==167574
    assert len(data[data.ano==2020])==53
    assert data.groupby('ano').size().index.tolist()==list(range(2017,2025))
    full=pd.read_csv('resultados/predicciones_completas.csv')
    reports=json.loads(Path('resultados/ajustes_completos.json').read_text(encoding='utf-8'))
    for record in reports:
        seed=record['seed']
        computed=metrics(full.casos,full[f'pinn_{seed}'])
        for key,value in computed.items():
            assert np.isclose(value,record['fit'][key],rtol=1e-10,atol=1e-10)
    checkpoint=torch.load('resultados/pinn_completa_2026.pt',weights_only=False)
    c=checkpoint['config']
    net=StatePINN(checkpoint['x0'],checkpoint['horizon'],c['width'],c['depth'])
    net.load_state_dict(checkpoint['state_dict'])
    nodes,weights=np.polynomial.legendre.leggauss(10)
    times=7*np.arange(417)[:,None]+3.5*(nodes[None,:]+1)
    with torch.no_grad():
        x=net(torch.tensor(times.reshape(-1,1)))
        flow=(net.rates()[0]*x[:,0]*x[:,4]).numpy().reshape(417,10)
        q10=RHO*N_REF*3.5*(flow*weights).sum(1)
        q5=net.weekly(417).numpy()
    quadrature_error=float(np.max(np.abs(q10-q5)))
    assert quadrature_error<0.1,quadrature_error
    rates=net.rates().detach().numpy()
    refined,_=solve(rates,checkpoint['x0'],417,rtol=1e-10,atol=1e-13)
    integration_error=float(np.max(np.abs(refined-full.edo_tasas_pinn_2026)))
    assert integration_error<.1,integration_error
    np.testing.assert_allclose(q5,full.pinn_2026,atol=1e-7,rtol=1e-10)
    temporal=pd.read_csv('resultados/predicciones_temporales.csv')
    test=temporal[temporal.particion=='prueba']
    report=json.loads(Path('resultados/evaluacion_temporal.json').read_text(encoding='utf-8'))
    assert report['pinn']['training_weeks']==365
    np.testing.assert_allclose(metrics(test.casos,test.pinn_temporal)['rmse'],report['test']['PINN']['rmse'])
    summary={'status':'OK','weekly_rows':417,'cases':167574,
             'quadrature_5_vs_10_max_cases':quadrature_error,
             'dop853_refinement_max_cases':integration_error,
             'metrics_recomputed':True,'checkpoint_reproduces_predictions':True,
             'test_year_excluded_from_training':True}
    Path('resultados/verificacion.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    print(json.dumps(summary,indent=2))


if __name__=='__main__':
    main()
