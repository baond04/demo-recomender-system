import sys, time
sys.path.insert(0, ".")
import torch
from pcrs.data import load_dataset
from pcrs.models import normalized_adjacency

ds = load_dataset(10)
A = normalized_adjacency(ds.train_u, ds.train_i, ds.n_users, ds.n_items)
n = A.shape[0]
E = torch.nn.Parameter(torch.randn(n, 64, device="cuda"))
rows, cols = A.indices()
vals = A.values()
csr = A.to_sparse_csr()
print("nnz", A._nnz(), "n", n)


def coo(e): return torch.sparse.mm(A, e)
def csrmm(e): return csr @ e
def scatter(e):
    return torch.zeros_like(e).index_add_(0, rows, e[cols] * vals.unsqueeze(1))


def bench(f, name, reps=50, grad=True):
    try:
        torch.cuda.synchronize(); t0 = time.perf_counter()
        for _ in range(reps):
            e = E
            for _ in range(3):
                e = f(e)
            if grad:
                loss = e.pow(2).sum(); loss.backward(); E.grad = None
        torch.cuda.synchronize()
        print(name, "ms per 3-layer forward+backward: %.2f" % (1000 * (time.perf_counter() - t0) / reps), flush=True)
    except Exception as ex:
        print(name, "FAILED", type(ex).__name__, str(ex)[:150])


for f, nm in ((coo, "coo"), (csrmm, "csr"), (scatter, "index_add")):
    bench(f, nm)
    bench(f, nm + " (no backward)", grad=False)
d = coo(E) - scatter(E)
print("max diff coo vs index_add", float(d.abs().max()))
