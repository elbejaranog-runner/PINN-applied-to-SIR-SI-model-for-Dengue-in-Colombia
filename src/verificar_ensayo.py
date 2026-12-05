"""Recalcula los resultados del ensayo sin depender de sus métricas guardadas."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from .modelo import metrics, solve
from .pinn import StatePINN,predict

def main():
    root=Path('resultados/ensayo_mejora')
    records=json.loads((root/'comparacion.json').read_text(encoding='utf-8'))
    originals=json.loads(Path('resultados/ajustes_completos.json').read_text(encoding='utf-8'))
    assert len(records)==4
    for r in records:
        name=f"fisica{r['physics_weight']}_{r['seed']}"
        base=torch.load(f"resultados/pinn_completa_{r['seed']}.pt",weights_only=False)
        saved=torch.load(root/(name+'.pt'),weights_only=False)
        model=StatePINN(base['x0'],base['horizon'],64,3)
        model.load_state_dict(saved['state_dict'])
        data=pd.read_csv(root/(name+'.csv'))
        np.testing.assert_allclose(predict(model,len(data)),data.pinn,rtol=1e-10,atol=1e-8)
        ode,_=solve(r['rates'],base['x0'],len(data),rtol=1e-10,atol=1e-13)
        np.testing.assert_allclose(ode,data.reintegracion,rtol=1e-5,atol=.001)
        for key,col in [('fit','pinn'),('reintegration','reintegracion')]:
            actual=metrics(data.casos,data[col])
            for metric in actual: np.testing.assert_allclose(actual[metric],r[key][metric],rtol=1e-10)
        original=next(x for x in originals if x['seed']==r['seed'])
        eligible=(r['fit']['rmse']<=original['fit']['rmse'] and
                  r['reintegration']['rmse']<original['ode_same_rates']['rmse'] and
                  r['gap']['rmse']<original['pinn_ode_gap']['rmse'])
        assert r['accepted']==eligible
    accepted=[w for w in [10,100] if all(r['accepted'] for r in records if r['physics_weight']==w)]
    decision=json.loads((root/'decision.json').read_text(encoding='utf-8'))
    assert decision=={'accepted_weights':accepted,'retain_original':not bool(accepted)}
    synthetic=json.loads((root/'sintetico_escala_local.json').read_text(encoding='utf-8'))
    data=pd.read_csv(root/'sintetico_escala_local.csv')
    truth,_=solve(synthetic['truth'],synthetic['x0'],52)
    np.testing.assert_allclose(truth,data.sintetico,rtol=1e-10)
    checkpoint=torch.load(root/'sintetico_escala_local.pt',weights_only=False)
    model=StatePINN(checkpoint['x0'],checkpoint['horizon'],64,3)
    model.load_state_dict(checkpoint['state_dict'])
    np.testing.assert_allclose(predict(model,52),data.pinn,rtol=1e-10,atol=1e-8)
    ode,_=solve(synthetic['rates'],synthetic['x0'],52,rtol=1e-10,atol=1e-13)
    np.testing.assert_allclose(ode,data.reintegracion,rtol=1e-5,atol=.001)
    assert 0<data.sintetico.max()<=synthetic['observed_peak']
    result={'status':'OK','real_runs':len(records),'synthetic_weeks':len(data),
            'checkpoint_predictions_verified':True,'independent_integration_verified':True}
    (root/'verificacion.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(result)

if __name__=='__main__': main()
