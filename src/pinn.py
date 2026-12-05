"""Red de estados, derivadas automáticas y entrenamiento de la PINN."""
import copy
import time
import numpy as np
import torch
from torch import nn
from .modelo import LOW, HIGH, MU, RHO, N_REF

torch.set_default_dtype(torch.float64)
torch.set_num_threads(2)


class StatePINN(nn.Module):
    def __init__(self, x0, horizon, width=32, depth=2, initial_rates=(.15,.2,1/7)):
        super().__init__()
        self.horizon = float(horizon)
        self.width, self.depth = width, depth
        sizes = [1] + [width]*depth + [5]
        layers = []
        for j in range(len(sizes)-1):
            linear = nn.Linear(sizes[j], sizes[j+1])
            nn.init.xavier_normal_(linear.weight)
            nn.init.zeros_(linear.bias)
            layers.append(linear)
            if j < len(sizes)-2:
                layers.append(nn.Tanh())
        self.network = nn.Sequential(*layers)
        self.register_buffer('log_x0', torch.tensor(np.log(x0)))
        self.register_buffer('lower', torch.tensor(LOW))
        self.register_buffer('upper', torch.tensor(HIGH))
        fraction = (np.asarray(initial_rates)-LOW)/(HIGH-LOW)
        self.raw_rates = nn.Parameter(torch.tensor(np.log(fraction/(1-fraction))))

    def rates(self):
        return self.lower + (self.upper-self.lower)*torch.sigmoid(self.raw_rates)

    def forward(self, t):
        z = self.log_x0 + t/(7+t)*self.network(2*t/self.horizon-1)
        return torch.cat((torch.softmax(z[:,:3],dim=1),
                          torch.softmax(z[:,3:],dim=1)),dim=1)

    def residual(self, t):
        t = t.detach().clone().requires_grad_(True)
        x = self(t)
        dx = torch.cat([torch.autograd.grad(x[:,j].sum(), t, create_graph=True)[0]
                        for j in range(5)], dim=1)
        sh, ih, rh, sv, iv = x.unbind(1)
        bh, bv, gamma = self.rates()
        h, v = bh*sh*iv, bv*sv*ih
        f = torch.stack((-h,h-gamma*ih,gamma*ih,MU*iv-v,v-MU*iv),dim=1)
        return dx-f

    def weekly(self, weeks, population=N_REF, rho=RHO):
        """Cuadratura de Gauss-Legendre de orden cinco en cada semana."""
        nodes, weights = np.polynomial.legendre.leggauss(5)
        t = 7*np.arange(weeks)[:,None]+3.5*(nodes[None,:]+1)
        x = self(torch.tensor(t.reshape(-1,1)))
        incidence = self.rates()[0]*x[:,0]*x[:,4]
        return rho*torch.as_tensor(population)*3.5*(incidence.reshape(weeks,5)*torch.tensor(weights)).sum(1)


def train(y, x0, config, seed=2026, population=N_REF, rho=RHO, output=None):
    torch.manual_seed(seed)
    np.random.seed(seed)
    start = time.perf_counter()
    y = np.asarray(y, dtype=float)
    n = len(y)
    model = StatePINN(x0, 7*n, config['width'], config['depth'])
    target = torch.tensor(y)
    scale = max(y.max(),1.0)
    flow_scale = scale/(rho*float(np.mean(population))*7)
    t = torch.linspace(0,7*n,config.get('collocation',4*n+1)).reshape(-1,1)
    history = []
    best = [float('inf'),None]
    evaluations = 0

    def objective():
        data = ((model.weekly(n,population,rho)-target)/scale).square().mean()
        physics = (model.residual(t)/flow_scale).square().mean()
        return config.get('data_weight',100)*data+config['physics_weight']*physics, data, physics

    def record(step, phase, loss, data, physics):
        history.append({'step':step,'phase':phase,'loss':float(loss.detach()),
                        'data':float(data.detach()),'physics':float(physics.detach())})
        if float(loss.detach()) < best[0]:
            best[:] = [float(loss.detach()), copy.deepcopy(model.state_dict())]

    adam = torch.optim.Adam(model.parameters(),lr=config.get('lr',.003))
    for step in range(config.get('adam_steps',2500)):
        adam.zero_grad()
        loss,data,physics = objective()
        if not torch.isfinite(loss):
            raise FloatingPointError('Pérdida no finita')
        if step%50 == 0:
            record(step,'Adam',loss,data,physics)
        loss.backward()
        adam.step()
        if (step+1)%500 == 0:
            print(f"  Adam {step+1}: {loss.item():.6g}",flush=True)
    loss,data,physics = objective()
    record(config.get('adam_steps',2500),'Adam',loss,data,physics)
    adam_metrics = {'loss':float(loss.detach()),'data':float(data.detach()),'physics':float(physics.detach())}
    model.load_state_dict(best[1])
    lbfgs_start_loss = best[0]
    lbfgs = torch.optim.LBFGS(model.parameters(),lr=1,max_iter=config.get('lbfgs_steps',500),
                             max_eval=config.get('lbfgs_steps',500)*5//4,
                             history_size=50,line_search_fn='strong_wolfe',
                             tolerance_grad=1e-8,tolerance_change=1e-11)
    def closure():
        nonlocal evaluations
        lbfgs.zero_grad()
        loss,data,physics = objective()
        record(evaluations,'L-BFGS',loss,data,physics)
        loss.backward()
        evaluations += 1
        return loss
    if config.get('lbfgs_steps',500):
        lbfgs.step(closure)
    loss,data,physics = objective()
    record(evaluations,'Final',loss,data,physics)
    model.load_state_dict(best[1])
    loss,data,physics = objective()
    grads = torch.autograd.grad(loss,tuple(model.parameters()))
    grad_inf = max(g.abs().max().item() for g in grads)
    info = {'config':config,'seed':seed,'seconds':time.perf_counter()-start,
            'rates':model.rates().detach().tolist(),'loss':loss.item(),
            'data_loss':data.item(),'physics_loss':physics.item(),
            'gradient_inf':grad_inf,'adam_end':adam_metrics,
            'lbfgs_start_loss':lbfgs_start_loss,'restored_best_adam':True,
            'lbfgs_evaluations':evaluations,'network_parameters':sum(p.numel() for p in model.network.parameters()),
            'flow_scale':flow_scale,'training_weeks':n,
            'termination':'presupuesto de optimización; gradiente final registrado'}
    if output:
        torch.save({'state_dict':model.state_dict(),'x0':list(x0),'horizon':7*n,
                    'config':config,'info':info},str(output)+'.pt')
    return model, info, history


def predict(model,weeks):
    with torch.no_grad():
        return model.weekly(weeks).numpy()


def physics_diagnostics(model, horizon, points=2001):
    t = torch.linspace(0,horizon,points).reshape(-1,1)
    residual = model.residual(t).detach().numpy()
    with torch.no_grad():
        x = model(t).numpy()
    return {'residual_rmse_per_day':np.sqrt(np.mean(residual**2,axis=0)).tolist(),
            'residual_rmse_overall':float(np.sqrt(np.mean(residual**2))),
            'human_mass_error':float(np.max(np.abs(x[:,:3].sum(1)-1))),
            'vector_mass_error':float(np.max(np.abs(x[:,3:].sum(1)-1))),
            'minimum_state':float(x.min()),
            'initial_error':float(np.max(np.abs(x[0]-np.exp(model.log_x0.numpy()))))}
