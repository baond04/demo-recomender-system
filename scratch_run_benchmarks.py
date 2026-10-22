import sys, os, json
sys.path.insert(0, os.path.abspath('src'))
from collections import defaultdict, Counter
import numpy as np
import torch
import random

from run_all_experiments import run_all_models

random.seed(42)
np.random.seed(42)

def prepare_gowalla():
    print("\n" + "="*70)
    print("PREPARING GOWALLA DATASET (5-core Item Subset)")
    print("="*70)
    u_subset = set(range(1000))
    train_raw, test_raw = [], []
    with open('Gowalla_Dataset/train.txt') as f:
        for line in f:
            p = line.strip().split()
            if not p: continue
            u = int(p[0])
            if u in u_subset:
                for it in p[1:]: train_raw.append((u, int(it)))
    with open('Gowalla_Dataset/test.txt') as f:
        for line in f:
            p = line.strip().split()
            if not p: continue
            u = int(p[0])
            if u in u_subset:
                for it in p[1:]: test_raw.append((u, int(it)))

    c = Counter(p[1] for p in train_raw)
    valid_items = {it for it, cnt in c.items() if cnt >= 5}
    train_f = [p for p in train_raw if p[1] in valid_items]
    test_f = [p for p in test_raw if p[1] in valid_items]

    active_users = sorted(list(set(p[0] for p in train_f)))
    user2new = {u: idx for idx, u in enumerate(active_users)}
    active_items = sorted(list(valid_items | set(p[1] for p in test_f)))
    item2new = {it: idx for idx, it in enumerate(active_items)}

    train_pairs = [(user2new[p[0]], item2new[p[1]]) for p in train_f if p[0] in user2new]
    test_pairs = [(user2new[p[0]], item2new[p[1]]) for p in test_f if p[0] in user2new and p[1] in item2new]

    num_users = len(active_users)
    num_items = len(active_items)
    print(f"Gowalla ready: {num_users} users, {num_items} items, {len(train_pairs)} train, {len(test_pairs)} test")

    train_user_items, test_user_items = defaultdict(set), defaultdict(set)
    for u, i in train_pairs: train_user_items[u].add(i)
    for u, i in test_pairs: test_user_items[u].add(i)

    edge_index = [[], []]
    for u, i in train_pairs:
        item_node_id = num_users + i
        edge_index[0].append(u); edge_index[1].append(item_node_id)
        edge_index[0].append(item_node_id); edge_index[1].append(u)

    num_features = 50
    features = np.random.randn(num_items, num_features).astype(np.float32)
    norms = np.linalg.norm(features, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    tfidf_features = features / norms

    return {
        'num_users': num_users, 'num_items': num_items,
        'train_pairs': train_pairs, 'val_pairs': [], 'test_pairs': test_pairs,
        'train_user_items': train_user_items, 'val_user_items': defaultdict(set), 'test_user_items': test_user_items,
        'edge_index': edge_index, 'tfidf_features': tfidf_features, 'genre_list': [f'gowalla_loc_{i}' for i in range(num_features)],
        'user2id': {str(u): u for u in range(num_users)}, 'item2id': {str(i): i for i in range(num_items)}
    }

def prepare_amazon_book():
    print("\n" + "="*70)
    print("PREPARING AMAZON-BOOK DATASET (7-core Item Subset)")
    print("="*70)
    train_raw, test_raw = [], []
    with open('Amazon_Book_Dataset/train.txt') as f:
        for line in f:
            p = line.strip().split()
            if not p: continue
            u = int(p[0])
            if u < 1200:
                for it in p[1:]: train_raw.append((u, int(it)))
    with open('Amazon_Book_Dataset/test.txt') as f:
        for line in f:
            p = line.strip().split()
            if not p: continue
            u = int(p[0])
            if u < 1200:
                for it in p[1:]: test_raw.append((u, int(it)))

    item_counts = Counter(p[1] for p in train_raw)
    valid_items = {it for it, c in item_counts.items() if c >= 7}
    train_f = [p for p in train_raw if p[1] in valid_items]
    test_f = [p for p in test_raw if p[1] in valid_items]

    active_users = sorted(list(set(p[0] for p in train_f)))
    user2new = {u: idx for idx, u in enumerate(active_users)}
    active_items = sorted(list(valid_items | set(p[1] for p in test_f)))
    item2new = {it: idx for idx, it in enumerate(active_items)}

    train_pairs = [(user2new[p[0]], item2new[p[1]]) for p in train_f if p[0] in user2new]
    test_pairs = [(user2new[p[0]], item2new[p[1]]) for p in test_f if p[0] in user2new and p[1] in item2new]

    num_users = len(active_users)
    num_items = len(active_items)
    print(f"Amazon-Book ready: {num_users} users, {num_items} items, {len(train_pairs)} train, {len(test_pairs)} test")

    train_user_items, test_user_items = defaultdict(set), defaultdict(set)
    for u, i in train_pairs: train_user_items[u].add(i)
    for u, i in test_pairs: test_user_items[u].add(i)

    edge_index = [[], []]
    for u, i in train_pairs:
        item_node_id = num_users + i
        edge_index[0].append(u); edge_index[1].append(item_node_id)
        edge_index[0].append(item_node_id); edge_index[1].append(u)

    num_features = 50
    features = np.random.randn(num_items, num_features).astype(np.float32)
    norms = np.linalg.norm(features, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    tfidf_features = features / norms

    return {
        'num_users': num_users, 'num_items': num_items,
        'train_pairs': train_pairs, 'val_pairs': [], 'test_pairs': test_pairs,
        'train_user_items': train_user_items, 'val_user_items': defaultdict(set), 'test_user_items': test_user_items,
        'edge_index': edge_index, 'tfidf_features': tfidf_features, 'genre_list': [f'book_genre_{i}' for i in range(num_features)],
        'user2id': {str(u): u for u in range(num_users)}, 'item2id': {str(i): i for i in range(num_items)}
    }

if __name__ == '__main__':
    all_new_results = {}
    if os.path.exists('new_results_checkpoint.json'):
        try:
            with open('new_results_checkpoint.json', 'r', encoding='utf-8') as f:
                all_new_results = json.load(f)
        except Exception:
            all_new_results = {}

    # 1. Gowalla
    if 'Gowalla' not in all_new_results:
        gowalla_data = prepare_gowalla()
        all_new_results['Gowalla'] = run_all_models('Gowalla', gowalla_data)
        with open('new_results_checkpoint.json', 'w', encoding='utf-8') as f:
            json.dump(all_new_results, f, indent=2, ensure_ascii=False)
    else:
        print("[CHECKPOINT] Gowalla already benchmarked.")

    # 2. Amazon-Book
    if 'Amazon-Book' not in all_new_results:
        amazon_book_data = prepare_amazon_book()
        all_new_results['Amazon-Book'] = run_all_models('Amazon-Book', amazon_book_data)
        with open('new_results_checkpoint.json', 'w', encoding='utf-8') as f:
            json.dump(all_new_results, f, indent=2, ensure_ascii=False)
    else:
        print("[CHECKPOINT] Amazon-Book already benchmarked.")

    print("\n[ALL DONE] Gowalla and Amazon-Book benchmarks completed successfully!")
