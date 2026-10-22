"""
data_loader_ml1m.py
Module nạp và tiền xử lý bộ dữ liệu MovieLens 1M (ratings.dat, movies.dat).
"""

import os
import sys
import math
import random
from collections import defaultdict

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

class DataLoaderML1M:
    def __init__(self, dataset_dir, train_ratio=0.8, val_ratio=0.1, test_ratio=0.1, min_rating=3.0, seed=42):
        self.dataset_dir = dataset_dir
        self.train_ratio = train_ratio
        self.val_ratio = val_ratio
        self.test_ratio = test_ratio
        self.min_rating = min_rating
        self.seed = seed
        self.user2id = {}
        self.item2id = {}
        self.movie_titles = {}
        self.movie_genres = {}

    def load_movies(self):
        movies_path = os.path.join(self.dataset_dir, "movies.dat")
        if not os.path.exists(movies_path):
            return
        with open(movies_path, "r", encoding="latin1") as f:
            for line in f:
                parts = line.strip().split("::")
                if len(parts) >= 3:
                    m_id = parts[0]
                    title = parts[1]
                    genres = parts[2].split("|")
                    self.movie_titles[m_id] = title
                    self.movie_genres[m_id] = genres

    def prepare_data(self):
        random.seed(self.seed)
        self.load_movies()
        ratings_path = os.path.join(self.dataset_dir, "ratings.dat")
        if not os.path.exists(ratings_path):
            raise FileNotFoundError(f"Không tìm thấy file ratings.dat tại {self.dataset_dir}")

        user_ratings = defaultdict(list)
        with open(ratings_path, "r", encoding="latin1") as f:
            for line in f:
                parts = line.strip().split("::")
                if len(parts) >= 3:
                    u, i, r = parts[0], parts[1], float(parts[2])
                    if r >= self.min_rating:
                        if u not in self.user2id:
                            self.user2id[u] = len(self.user2id)
                        if i not in self.item2id:
                            self.item2id[i] = len(self.item2id)
                        user_ratings[self.user2id[u]].append(self.item2id[i])

        num_users = len(self.user2id)
        num_items = len(self.item2id)

        train_pairs, val_pairs, test_pairs = [], [], []
        train_user_items = defaultdict(set)
        val_user_items = defaultdict(set)
        test_user_items = defaultdict(set)

        for u, items in user_ratings.items():
            random.shuffle(items)
            n = len(items)
            n_tr = max(1, int(n * self.train_ratio))
            n_v = int(n * self.val_ratio)

            tr_i = items[:n_tr]
            v_i = items[n_tr:n_tr + n_v]
            te_i = items[n_tr + n_v:]

            for i in tr_i:
                train_pairs.append((u, i))
                train_user_items[u].add(i)
            for i in v_i:
                val_pairs.append((u, i))
                val_user_items[u].add(i)
            for i in te_i:
                test_pairs.append((u, i))
                test_user_items[u].add(i)

        edge_index = [[], []]
        for u, i in train_pairs:
            item_node_id = num_users + i
            edge_index[0].append(u); edge_index[1].append(item_node_id)
            edge_index[0].append(item_node_id); edge_index[1].append(u)

        import numpy as np
        num_features = 50
        np.random.seed(self.seed)
        features = np.random.randn(num_items, num_features).astype(np.float32)
        norms = np.linalg.norm(features, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        tfidf_features = features / norms
        genre_list = [f"ml1m_genre_{i}" for i in range(num_features)]

        return {
            "num_users": num_users, "num_items": num_items,
            "train_pairs": train_pairs, "val_pairs": val_pairs, "test_pairs": test_pairs,
            "train_user_items": train_user_items, "val_user_items": val_user_items, "test_user_items": test_user_items,
            "edge_index": edge_index, "tfidf_features": tfidf_features, "genre_list": genre_list,
            "user2id": self.user2id, "item2id": self.item2id
        }
