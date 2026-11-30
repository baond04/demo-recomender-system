"""Một lần huấn luyện: L = L_rec + lambda * L_cl + beta * L_reg, chọn checkpoint theo Recall@20 trên val.

L_rec là cross-entropy lấy mẫu với M mẫu âm:
    L_rec = -log( exp(s_ui) / (exp(s_ui) + sum_j exp(s_uj)) )
Khi M = 1 công thức này đúng bằng BPR: -log sigma(s_ui - s_uj).
"""
from __future__ import annotations

import copy
import json
import logging
import random
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

from .metrics import evaluate
from .models import MODELS

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"

DEFAULTS = {
    "dim": 64, "n_layers": 3, "lr": 1e-3, "batch_size": 2048, "reg": 1e-4, "negatives": 1,
    "cl_weight": 0.0, "tau": 0.2, "eps": 0.1, "edge_drop": 0.1,
    "max_epochs": 1000, "eval_every": 10, "patience": 10,
}


def set_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def sample_negatives(users: torch.Tensor, m: int, ds) -> torch.Tensor:
    """Lấy mẫu đều (B, M) trên GPU, loại Item đã train bằng tìm nhị phân trên khóa đã sắp xếp."""
    neg = torch.randint(0, ds.n_items, (len(users), m), device=ds.device)
    u = users.unsqueeze(1).expand_as(neg)
    for _ in range(10):
        keys = u * ds.n_items + neg
        pos = torch.searchsorted(ds.train_keys, keys).clamp(max=len(ds.train_keys) - 1)
        bad = ds.train_keys[pos] == keys
        if not bad.any():
            break
        neg[bad] = torch.randint(0, ds.n_items, (int(bad.sum()),), device=ds.device)
    return neg


def rec_loss(s_pos: torch.Tensor, s_neg: torch.Tensor) -> torch.Tensor:
    """s_pos: (B,), s_neg: (B, M). Cross-entropy với nhãn đúng ở cột 0."""
    logits = torch.cat([s_pos.unsqueeze(1), s_neg], dim=1)
    return F.cross_entropy(logits, torch.zeros(len(s_pos), dtype=torch.long, device=s_pos.device))


def train_step(model, ds, users, pos, cfg, opt) -> tuple[float, float]:
    """Một batch: (1) lấy mẫu âm, (2) lan truyền lấy vector khách U và món I, (3) điểm s = z_u . z_i cho món đã gọi và món âm,
    (4) L = L_rec + reg * L_reg (+ cl_weight * InfoNCE nếu là mô hình tương phản), (5) lan truyền ngược, Adam cập nhật."""
    neg = sample_negatives(users, cfg["negatives"], ds)
    U, I = model.encode()
    u = U[users]
    s_pos = (u * I[pos]).sum(1)
    s_neg = (u.unsqueeze(1) * I[neg]).sum(2)
    l_rec = rec_loss(s_pos, s_neg)
    e_u, e_p, e_n = model.user(users), model.item(pos), model.item(neg)
    l_reg = 0.5 * (e_u.pow(2).sum() + e_p.pow(2).sum() + e_n.pow(2).sum()) / len(users)
    loss = l_rec + cfg["reg"] * l_reg
    l_cl = torch.zeros((), device=ds.device)
    if cfg["cl_weight"] > 0:
        l_cl = model.cl_loss(users.unique(), pos.unique())
        loss = loss + cfg["cl_weight"] * l_cl
    opt.zero_grad(set_to_none=True)
    loss.backward()
    opt.step()
    return float(l_rec.detach()), float(l_cl.detach())


def run(model_name: str, ds, seed: int, overrides: dict | None = None, label: str | None = None,
        log: logging.Logger | None = None, test: bool = True, per_user: bool = False) -> dict:
    cfg = {**DEFAULTS, **(overrides or {})}
    log = log or logging.getLogger("crs")
    set_seed(seed)
    device = ds.device
    cuda = device.type == "cuda"
    if cuda:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(device)
    model = MODELS[model_name](ds, **cfg).to(device)
    label = label or model_name
    result = {"model": label, "base_model": model_name, "seed": seed, "dataset": ds.name, "config": cfg,
              "device": torch.cuda.get_device_name(0) if cuda else "cpu"}
    start = time.perf_counter()
    curve, best_state, best_val, best_epoch, bad, epochs_run, step_times = [], None, -1.0, 0, 0, 0, []
    n_params = 0

    if model.trainable:
        n_params = sum(p.numel() for p in model.parameters())
        opt = torch.optim.Adam(model.parameters(), lr=cfg["lr"])
        n = len(ds.train_u)
        for epoch in range(1, cfg["max_epochs"] + 1):
            t0 = time.perf_counter()
            model.train()
            model.on_epoch_start()
            perm = torch.randperm(n, device=device)
            total_rec = total_cl = 0.0
            batches = 0
            for b in range(0, n, cfg["batch_size"]):
                idx = perm[b : b + cfg["batch_size"]]
                rec, cl = train_step(model, ds, ds.train_u[idx], ds.train_i[idx], cfg, opt)
                total_rec += rec
                total_cl += cl
                batches += 1
            if cuda:
                torch.cuda.synchronize()
            step_times.append(time.perf_counter() - t0)
            epochs_run = epoch
            if epoch % cfg["eval_every"] == 0 or epoch == cfg["max_epochs"]:
                model.eval()
                with torch.no_grad():
                    U, I = model.encode()
                val = evaluate(U, I, ds, "val", ks=(20,))
                score = val["recall@20"]
                curve.append({"epoch": epoch, "rec_loss": total_rec / batches, "cl_loss": total_cl / batches,
                              "val_recall@20": score, "val_ndcg@20": val["ndcg@20"]})
                log.info("%s seed=%d epoch=%d rec=%.4f cl=%.4f val_recall@20=%.4f", label, seed, epoch,
                         total_rec / batches, total_cl / batches, score)
                if score > best_val:
                    best_val, best_epoch, bad = score, epoch, 0
                    best_state = copy.deepcopy(model.state_dict())
                else:
                    bad += 1
                    if bad >= cfg["patience"]:
                        log.info("%s seed=%d dừng sớm tại epoch %d (tốt nhất %d)", label, seed, epoch, best_epoch)
                        break
        if best_state is not None:
            model.load_state_dict(best_state)

    train_time = time.perf_counter() - start
    model.eval()
    with torch.no_grad():
        t0 = time.perf_counter()
        U, I = model.encode()
        if cuda:
            torch.cuda.synchronize()
        encode_time = time.perf_counter() - t0
    result.update(
        train_seconds=train_time, epochs_run=epochs_run, best_epoch=best_epoch,
        seconds_per_epoch=float(np.mean(step_times)) if step_times else 0.0,
        encode_seconds=encode_time, n_params=n_params,
        peak_gpu_mb=torch.cuda.max_memory_allocated(device) / 2**20 if cuda else 0.0,
        curve=curve, val=evaluate(U, I, ds, "val"),
    )
    if test:
        t0 = time.perf_counter()
        test_res = evaluate(U, I, ds, "test", per_user=per_user)
        result["test_eval_seconds"] = time.perf_counter() - t0
        extra = {k: test_res.pop(k) for k in list(test_res) if k.startswith("_")}
        result["test"] = test_res
        if per_user:
            result["_per_user"] = extra
    result["_emb"] = (U.detach().cpu(), I.detach().cpu())
    return result


def slug(name: str) -> str:
    return name.replace("+", "_").replace(" ", "_").replace("(", "").replace(")", "")


def save_result(res: dict, sub: str = "foodcom") -> Path:
    out = RESULTS / sub
    out.mkdir(parents=True, exist_ok=True)
    path = out / f"{slug(res['model'])}_seed{res['seed']}.json"
    path.write_text(json.dumps({k: v for k, v in res.items() if not k.startswith("_")}, indent=2), encoding="utf-8")
    return path
