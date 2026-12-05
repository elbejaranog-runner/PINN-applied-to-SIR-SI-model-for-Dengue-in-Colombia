import unittest
import numpy as np
import torch
from src.comparar_perdidas import ComparisonPINN,loss_terms,X0
from src.modelo import solve
from src.pinn import train


class LossTests(unittest.TestCase):
    def test_explicit_initial_term_has_gradient(self):
        torch.manual_seed(7)
        model=ComparisonPINN(X0,182,ic_mode='explicita')
        initial=(model(torch.zeros((1,1)))[0]-torch.tensor(X0)).square().sum()
        self.assertGreater(initial.item(),0)
        initial.backward()
        self.assertGreater(sum(p.grad.abs().sum().item() for p in model.network.parameters()),0)

    def test_hard_constraint_zero_initial_loss(self):
        model=ComparisonPINN(X0,182,ic_mode='exacta')
        np.testing.assert_allclose(model(torch.zeros((1,1))).detach().numpy()[0],X0,atol=1e-14)

    def test_incidence_loss_does_not_use_hidden_states(self):
        model=ComparisonPINN(X0,182)
        times=torch.tensor([[7.],[14.]])
        target=torch.tensor([100.,200.])
        collocation=torch.linspace(0,14,9).reshape(-1,1)
        a=loss_terms(model,times,torch.zeros((2,5)),target,'incidencia',collocation)[0]
        b=loss_terms(model,times,torch.ones((2,5)),target,'incidencia',collocation)[0]
        self.assertEqual(a.item(),b.item())

    def test_optimizer_restores_best_before_lbfgs(self):
        y,_=solve([.35,.45,.1],X0,2)
        config={'width':8,'depth':1,'physics_weight':1.,'adam_steps':12,'lbfgs_steps':2,'lr':.1}
        _,info,history=train(y,X0,config)
        minimum=min(r['loss'] for r in history if r['phase']=='Adam')
        self.assertAlmostEqual(info['lbfgs_start_loss'],minimum)
        self.assertTrue(info['restored_best_adam'])


if __name__=='__main__':
    unittest.main()
