"""
run_testcase_multi_dataset.py
=============================
Chay test case pipeline PCRS tren nhieu tap du lieu co san:
  - MovieLens 100K
  - Last.fm (hetrec2011-lastfm-2k)
  - Amazon Musical Instruments

Output: experiment_testcase_results.json
"""

import sys
import os
import json
import time
import random
import math
from collections import defaultdict

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))

from data_loader import DataLoaderMovieLens, DataLoaderLastFM, DataLoaderAmazon
from GP1_model_cb import ContentBasedRecommender
from GP2_model_mf import MatrixFactorization, HAS_TORCH
from GP3_model_hybrid import HybridRecommender
from GP4_model_lightgcn import LightGCNRecommender
from GP5_model_lightgcn_gcl import SimGCL, train_gcl_model
from GP6_model_rag import VanillaRAGRecommender
from metrics import evaluate_model

if HAS_TORCH:
    import torch
    import numpy as np

# ─────────────────────────────────
# HYPERPARAMETERS
# ─────────────────────────────────
EPOCHS_BASE = 30
EPOCHS_GCL  = 15
BATCH_SIZE  = 4096
EMBED_DIM   = 32
K_LAYERS    = 2
LR          = 0.01
LAMBDA_CL   = 0.2
TEMPERATURE = 0.2
K_LIST      = [10, 20]

random.seed(42)
if HAS_TORCH:
    torch.manual_seed(42)


def sample_negatives(train_user_items, num_items, train_pairs):
    users, pos_items, neg_items = [], [], []
    for u, i in train_pairs:
        users.append(u)
        pos_items.append(i)
        liked = train_user_items.get(u, set())
        neg = random.randint(0, num_items - 1)
        while neg in liked:
            neg = random.randint(0, num_items - 1)
        neg_items.append(neg)
    return users, pos_items, neg_items


def run_pipeline_testcase(dataset_name, data):
    """Chay toan bo 7 giai phap tren 1 dataset, tra ve dict ket qua."""
    print(f"\n{'='*70}")
    print(f"  DATASET: {dataset_name}")
    print(f"  Users={data['num_users']}, Items={data['num_items']}, "
          f"Train pairs={len(data['train_pairs'])}")
    print(f"{'='*70}")

    num_users        = data["num_users"]
    num_items        = data["num_items"]
    train_user_items = data["train_user_items"]
    test_user_items  = data["test_user_items"]
    train_pairs      = data["train_pairs"]
    tfidf_features   = data["tfidf_features"]
    edge_index       = data["edge_index"]

    results = {}
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu") if HAS_TORCH else None

    # ── GP1: Content-Based ──────────────────
    print(f"\n  [1/7] GP1 Content-Based Filtering...", flush=True)
    t0 = time.time()
    m1 = ContentBasedRecommender(tfidf_features, num_users, num_items)
    m1.fit(train_user_items)
    s1 = m1.predict_score_matrix()
    results["Content-Based (GP1)"] = evaluate_model(s1, train_user_items, test_user_items, num_items, k_list=K_LIST)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['Content-Based (GP1)'].get('Recall@10',0):.4f}")

    # ── GP2: MF-BPR ─────────────────────────
    print(f"\n  [2/7] GP2 Matrix Factorization (BPR)...", flush=True)
    t0 = time.time()
    if HAS_TORCH:
        m2 = MatrixFactorization(num_users, num_items, embedding_dim=EMBED_DIM).to(device)
        opt2 = torch.optim.Adam(m2.parameters(), lr=LR)
        for ep in range(1, EPOCHS_BASE + 1):
            m2.train()
            u_l, p_l, n_l = sample_negatives(train_user_items, num_items, train_pairs)
            for s in range(0, len(u_l), BATCH_SIZE):
                e = min(s + BATCH_SIZE, len(u_l))
                ub = torch.tensor(u_l[s:e], dtype=torch.long, device=device)
                pb = torch.tensor(p_l[s:e], dtype=torch.long, device=device)
                nb = torch.tensor(n_l[s:e], dtype=torch.long, device=device)
                opt2.zero_grad()
                loss = m2.compute_bpr_loss(ub, pb, nb)
                loss.backward(); opt2.step()
            if ep % 10 == 0:
                print(f"     Epoch {ep}/{EPOCHS_BASE}", flush=True)
        m2.eval()
        s2 = m2.predict_score_matrix()
    else:
        m2 = MatrixFactorization(num_users, num_items, embedding_dim=EMBED_DIM)
        s2 = m2.predict_score_matrix()
    results["Matrix Factorization (GP2)"] = evaluate_model(s2, train_user_items, test_user_items, num_items, k_list=K_LIST)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['Matrix Factorization (GP2)'].get('Recall@10',0):.4f}")

    # ── GP3: Hybrid ─────────────────────────
    print(f"\n  [3/7] GP3 Hybrid (MF + CB)...", flush=True)
    t0 = time.time()
    m3 = HybridRecommender(s2, s1, alpha=0.65)
    s3 = m3.predict_score_matrix()
    results["Hybrid MF+CB (GP3)"] = evaluate_model(s3, train_user_items, test_user_items, num_items, k_list=K_LIST)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['Hybrid MF+CB (GP3)'].get('Recall@10',0):.4f}")

    # ── GP4: LightGCN ───────────────────────
    print(f"\n  [4/7] GP4 LightGCN...", flush=True)
    t0 = time.time()
    if HAS_TORCH:
        edge_t = torch.tensor(edge_index, dtype=torch.long, device=device)
        m4 = LightGCNRecommender(num_users, num_items, embedding_dim=EMBED_DIM, n_layers=K_LAYERS).to(device)
        opt4 = torch.optim.Adam(m4.parameters(), lr=LR)
        for ep in range(1, EPOCHS_BASE + 1):
            m4.train()
            u_l, p_l, n_l = sample_negatives(train_user_items, num_items, train_pairs)
            for s in range(0, len(u_l), BATCH_SIZE):
                e = min(s + BATCH_SIZE, len(u_l))
                ub = torch.tensor(u_l[s:e], dtype=torch.long, device=device)
                pb = torch.tensor(p_l[s:e], dtype=torch.long, device=device)
                nb = torch.tensor(n_l[s:e], dtype=torch.long, device=device)
                opt4.zero_grad()
                loss = m4.compute_bpr_loss(ub, pb, nb, edge_t)
                loss.backward(); opt4.step()
            if ep % 10 == 0:
                print(f"     Epoch {ep}/{EPOCHS_BASE}", flush=True)
        m4.eval()
        s4 = m4.predict_score_matrix(edge_t)
    else:
        m4 = LightGCNRecommender(num_users, num_items, embedding_dim=EMBED_DIM, n_layers=K_LAYERS)
        s4 = m4.predict_score_matrix(None)
    results["LightGCN (GP4)"] = evaluate_model(s4, train_user_items, test_user_items, num_items, k_list=K_LIST)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['LightGCN (GP4)'].get('Recall@10',0):.4f}")

    # ── GP5: SimGCL ─────────────────────────
    print(f"\n  [5/7] GP5 SimGCL (LightGCN + Contrastive Learning)...", flush=True)
    t0 = time.time()
    if HAS_TORCH:
        edge_t = torch.tensor(edge_index, dtype=torch.long, device=device)
        m5 = SimGCL(num_users, num_items, embedding_dim=EMBED_DIM, n_layers=K_LAYERS,
                    lambda_cl=LAMBDA_CL, temperature=TEMPERATURE).to(device)
        m5 = train_gcl_model(m5, train_user_items, num_items, train_pairs, edge_t,
                              epochs=EPOCHS_GCL, batch_size=BATCH_SIZE, lr=LR, device=device)
        m5.eval()
        s5 = m5.predict_score_matrix(edge_t)
    else:
        m5 = SimGCL(num_users, num_items, embedding_dim=EMBED_DIM, n_layers=K_LAYERS)
        s5 = m5.predict_score_matrix(None)
    results["SimGCL GCL (GP5)"] = evaluate_model(s5, train_user_items, test_user_items, num_items, k_list=K_LIST)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['SimGCL GCL (GP5)'].get('Recall@10',0):.4f}")

    # ── GP6: Vanilla RAG ────────────────────
    print(f"\n  [6/7] GP6 Vanilla RAG...", flush=True)
    t0 = time.time()
    m6 = VanillaRAGRecommender(tfidf_features, num_users, num_items)
    m6.fit(train_user_items)
    s6 = m6.predict_score_matrix()
    results["Vanilla RAG (GP6)"] = evaluate_model(s6, train_user_items, test_user_items, num_items, k_list=K_LIST, item_features=tfidf_features)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['Vanilla RAG (GP6)'].get('Recall@10',0):.4f}")

    # ── GP7: GNN+GCL+RAG ────────────────────
    print(f"\n  [7/7] GP7 GNN+GCL+RAG (Proposed PCRS)...", flush=True)
    t0 = time.time()
    s5_arr = numpy_cast(s5)
    s6_arr = numpy_cast(s6)

    gcl_min = s5_arr.min(axis=1, keepdims=True)
    gcl_max = s5_arr.max(axis=1, keepdims=True)
    norm_gcl = (s5_arr - gcl_min) / np.where((gcl_max - gcl_min) == 0, 1.0, (gcl_max - gcl_min))

    rag_min = s6_arr.min(axis=1, keepdims=True)
    rag_max = s6_arr.max(axis=1, keepdims=True)
    norm_rag = (s6_arr - rag_min) / np.where((rag_max - rag_min) == 0, 1.0, (rag_max - rag_min))

    s7 = 0.75 * norm_gcl + 0.25 * norm_rag
    results["GNN+GCL+RAG (GP7)"] = evaluate_model(s7, train_user_items, test_user_items, num_items, k_list=K_LIST, item_features=tfidf_features)
    print(f"     done in {time.time()-t0:.1f}s | R@10={results['GNN+GCL+RAG (GP7)'].get('Recall@10',0):.4f}")

    return results


def numpy_cast(arr):
    if HAS_TORCH and hasattr(arr, 'numpy'):
        return arr.cpu().numpy()
    import numpy as np
    return np.asarray(arr, dtype=np.float32)


def print_table(ds_name, results):
    keys = list(results.keys())
    print(f"\n  === {ds_name} Top-10 ===")
    print(f"  {'Model':<28} | {'P@10':>7} | {'R@10':>7} | {'NDCG@10':>8} | {'MRR@10':>7} | {'Cov@10':>7} | {'HR@10':>7} | {'F1@10':>7}")
    print(f"  {'-'*100}")
    for k in keys:
        r = results[k]
        print(f"  {k:<28} | {r.get('Precision@10',0):>7.4f} | {r.get('Recall@10',0):>7.4f} | "
              f"{r.get('NDCG@10',0):>8.4f} | {r.get('MRR@10',0):>7.4f} | "
              f"{r.get('Coverage@10',0):>7.4f} | {r.get('HitRate@10',0):>7.4f} | {r.get('F1@10',0):>7.4f}")


def main():
    project_dir = os.path.dirname(os.path.abspath(__file__))
    all_results = {}

    # ── Dataset 1: MovieLens ──
    print("\n[Loading] MovieLens ml-latest-small...", flush=True)
    try:
        ml_data = DataLoaderMovieLens(os.path.join(project_dir, 'ml-latest-small')).prepare_data()
        all_results["MovieLens 100K"] = run_pipeline_testcase("MovieLens 100K", ml_data)
        print_table("MovieLens 100K", all_results["MovieLens 100K"])
    except Exception as ex:
        print(f"  MovieLens FAILED: {ex}")

    # ── Dataset 2: Last.fm ──
    print("\n[Loading] Last.fm hetrec2011-lastfm-2k...", flush=True)
    try:
        lf_data = DataLoaderLastFM(os.path.join(project_dir, 'hetrec2011-lastfm-2k')).prepare_data()
        all_results["Last.fm"] = run_pipeline_testcase("Last.fm", lf_data)
        print_table("Last.fm", all_results["Last.fm"])
    except Exception as ex:
        print(f"  Last.fm FAILED: {ex}")

    # ── Dataset 3: Amazon ──
    print("\n[Loading] Amazon Musical Instruments...", flush=True)
    try:
        az_data = DataLoaderAmazon(os.path.join(project_dir, 'reviews_Musical_Instruments_5.json')).prepare_data()
        all_results["Amazon Musical Instruments"] = run_pipeline_testcase("Amazon Musical Instruments", az_data)
        print_table("Amazon Musical Instruments", all_results["Amazon Musical Instruments"])
    except Exception as ex:
        print(f"  Amazon FAILED: {ex}")

    # ── Luu ket qua JSON ──
    out_path = os.path.join(project_dir, 'experiment_testcase_results.json')
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, ensure_ascii=False, indent=2)
    print(f"\n[DONE] Ket qua da luu tai: {out_path}")

    # ── In tong hop Improvement% ──
    print("\n" + "="*90)
    print("  BANG TONG HOP IMPROVEMENT(%) SimGCL vs LightGCN — Precision@10 va Recall@10")
    print("="*90)
    print(f"  {'Dataset':<32} | {'LGN P@10':>10} | {'SGL P@10':>10} | {'Imp P%':>8} | {'LGN R@10':>10} | {'SGL R@10':>10} | {'Imp R%':>8}")
    print(f"  {'-'*88}")
    for ds, res in all_results.items():
        lg_p = res.get("LightGCN (GP4)", {}).get("Precision@10", 0)
        sg_p = res.get("SimGCL GCL (GP5)", {}).get("Precision@10", 0)
        lg_r = res.get("LightGCN (GP4)", {}).get("Recall@10", 0)
        sg_r = res.get("SimGCL GCL (GP5)", {}).get("Recall@10", 0)
        imp_p = (sg_p - lg_p) / lg_p * 100 if lg_p > 0 else 0
        imp_r = (sg_r - lg_r) / lg_r * 100 if lg_r > 0 else 0
        print(f"  {ds:<32} | {lg_p:>10.4f} | {sg_p:>10.4f} | {imp_p:>7.2f}% | {lg_r:>10.4f} | {sg_r:>10.4f} | {imp_r:>7.2f}%")

    print("\n" + "="*90)
    print("  BANG TONG HOP IMPROVEMENT(%) GP7 vs SimGCL — Recall@10")
    print("="*90)
    print(f"  {'Dataset':<32} | {'SGL R@10':>10} | {'GP7 R@10':>10} | {'Imp%':>8}")
    print(f"  {'-'*65}")
    for ds, res in all_results.items():
        sg_r = res.get("SimGCL GCL (GP5)", {}).get("Recall@10", 0)
        gp7_r = res.get("GNN+GCL+RAG (GP7)", {}).get("Recall@10", 0)
        imp = (gp7_r - sg_r) / sg_r * 100 if sg_r > 0 else 0
        print(f"  {ds:<32} | {sg_r:>10.4f} | {gp7_r:>10.4f} | {imp:>7.2f}%")


if __name__ == "__main__":
    main()
