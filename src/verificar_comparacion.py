"""Verifica los modelos y las métricas del control sintético guardado."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from .comparar_perdidas import ComparisonPINN,X0,TRUTH,WEEKS,ROOT
from .modelo import metrics,solve,RHO,N_REF


def main():
    results=json.loads((ROOT/'comparacion.json').read_text(encoding='utf-8'))
    assert len(results)==8
    audit=[]
    for r in results:
        checkpoint=torch.load(ROOT/(r['id']+'.pt'),weights_only=False)
        net=ComparisonPINN(X0,7*WEEKS,ic_mode=r['ic_mode'])
        net.load_state_dict(checkpoint['state_dict'])
        frame=pd.read_csv(ROOT/(r['id']+'_predicciones.csv'))
        with torch.no_grad():
            predicted=net.weekly(WEEKS).numpy()
            rates=net.rates().numpy()
            nodes,weights=np.polynomial.legendre.leggauss(10)
            times=7*np.arange(WEEKS)[:,None]+3.5*(nodes[None,:]+1)
            x=net(torch.tensor(times.reshape(-1,1)))
            flux=(net.rates()[0]*x[:,0]*x[:,4]).numpy().reshape(WEEKS,10)
            refined=RHO*N_REF*3.5*(flux*weights).sum(1)
        np.testing.assert_allclose(predicted,frame.pinn,atol=1e-7,rtol=1e-10)
        np.testing.assert_allclose(rates,r['rates'],rtol=1e-12)
        calculated=metrics(frame.verdad,frame.pinn)
        for key,value in calculated.items():
            np.testing.assert_allclose(value,r['fit'][key],rtol=1e-9,atol=1e-7)
        error=100*np.mean(np.abs(rates-TRUTH)/TRUTH)
        np.testing.assert_allclose(error,r['mean_parameter_error_percent'],rtol=1e-10)
        np.testing.assert_allclose(r['lbfgs_start_loss'],r['adam_best_loss'],atol=1e-14)
        if r['ic_mode']=='exacta':
            assert r['diagnostics']['initial_error']<1e-12
        assert r['diagnostics']['human_mass_error']<1e-12
        assert r['diagnostics']['vector_mass_error']<1e-12
        assert r['diagnostics']['minimum_state']>0
        numerical_gap=float(np.max(np.abs(predicted-refined)))
        assert numerical_gap/frame.verdad.max()<1e-4
        ode,_=solve(rates,X0,WEEKS,rtol=1e-11,atol=1e-14)
        integration_gap=float(np.max(np.abs(ode-frame.edo_ci_verdadera)))
        assert integration_gap<.01
        audit.append({'id':r['id'],'quadrature_max_cases':numerical_gap,
                      'quadrature_relative_peak':numerical_gap/frame.verdad.max(),
                      'ode_refinement_max_cases':integration_gap})
    (ROOT/'verificacion.json').write_text(json.dumps({'status':'OK','runs':8,'checks':audit},indent=2),encoding='utf-8')
    print(json.dumps(audit,indent=2))


if __name__=='__main__':
    main()
