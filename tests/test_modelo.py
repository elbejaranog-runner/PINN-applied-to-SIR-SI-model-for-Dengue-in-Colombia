import unittest
import numpy as np
import torch
from src.modelo import rhs,solve,initial_state
from src.pinn import StatePINN
from src.preparar_datos import week_start


class ModelTests(unittest.TestCase):
    def test_conservation_rhs(self):
        rng=np.random.default_rng(34)
        for _ in range(20):
            x=np.r_[rng.dirichlet([1,1,1]),rng.dirichlet([1,1])]
            f=rhs(0,x,[.35,.45,.1])
            self.assertAlmostEqual(sum(f[:3]),0.)
            self.assertAlmostEqual(sum(f[3:]),0.)

    def test_incidence_is_susceptible_depletion(self):
        x0=np.array([.98,.01,.01,.95,.05])
        cases,x=solve([.35,.45,.1],x0,26,population=1,rho=1)
        np.testing.assert_allclose(cases,x[:-1,0]-x[1:,0],atol=1e-10)
        self.assertGreaterEqual(x.min(),-1e-10)
        np.testing.assert_allclose(x[:,:3].sum(1),1,atol=1e-10)

    def test_hard_initial_and_population_constraints(self):
        x0=initial_state(81)
        net=StatePINN(x0,365)
        x=net(torch.tensor([[0.],[20.],[365.]])).detach().numpy()
        np.testing.assert_allclose(x[0],x0,atol=1e-14)
        np.testing.assert_allclose(x[:,:3].sum(1),1,atol=1e-14)
        np.testing.assert_allclose(x[:,3:].sum(1),1,atol=1e-14)
        self.assertTrue((x>0).all())

    def test_autodiff_against_finite_difference(self):
        net=StatePINN(initial_state(81),365)
        t=torch.tensor([[40.],[140.]])
        residual=net.residual(t).detach().numpy()
        h=1e-3
        dx=((net(t+h)-net(t-h))/(2*h)).detach().numpy()
        f=np.array([rhs(0,x,net.rates().detach().numpy()) for x in net(t).detach().numpy()])
        np.testing.assert_allclose(residual,dx-f,atol=1e-9,rtol=1e-5)

    def test_epiweek_53_and_continuity(self):
        self.assertEqual((week_start(2021)-week_start(2020)).days,371)
        self.assertEqual((week_start(2025)-week_start(2017)).days,417*7)


if __name__=='__main__':
    unittest.main()
