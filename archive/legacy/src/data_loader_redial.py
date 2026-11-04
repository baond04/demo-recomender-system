"""
Module nạp và tiền xử lý dữ liệu ReDial (Recommendation Dialogues)
Theo chuẩn quốc tế: Li et al., NeurIPS 2018
Phục vụ đánh giá năng lực hội thoại (BLEU-4, ROUGE-L, Distinct-N)
"""

import json
import os
import re
from typing import List, Dict, Any, Optional
import pandas as pd


class DataLoaderReDial:
    """
    Nạp dữ liệu hội thoại ReDial từ các file JSONL.
    """
    def __init__(self, data_dir: str = 'ReDial_Dataset'):
        self.data_dir = data_dir
        self.movies_df = None
        self.movie_id2name = {}
        self._load_movies()

    def _load_movies(self):
        movies_path = os.path.join(self.data_dir, 'movies_merged.csv')
        if os.path.exists(movies_path):
            try:
                self.movies_df = pd.read_csv(movies_path)
                # Map movie ID to title
                if 'movieName' in self.movies_df.columns:
                    for _, row in self.movies_df.iterrows():
                        m_id = str(row.get('movieId', ''))
                        m_name = str(row.get('movieName', ''))
                        self.movie_id2name[m_id] = m_name
            except Exception as e:
                print(f"Warning loading movies: {e}")

    def load_dialogues(self, split: str = 'test.jsonl', max_dialogs: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Đọc các hội thoại từ file JSONL.
        Trả về danh sách các hội thoại có cấu trúc lượt hỏi-đáp.
        """
        path = os.path.join(self.data_dir, split)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Không tìm thấy file: {path}")

        dialogues = []
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if not line.strip():
                    continue
                data = json.loads(line)
                dialogues.append(data)
                if max_dialogs and len(dialogues) >= max_dialogs:
                    break
        return dialogues

    def extract_evaluation_samples(self, split: str = 'test.jsonl', max_samples: int = 100) -> List[Dict[str, Any]]:
        """
        Trích xuất các cặp (Ngữ cảnh C_{t-1}, Câu hỏi/Phát ngôn q_t, Câu trả lời chuẩn r*)
        để đánh giá sinh ngôn ngữ tự nhiên.
        """
        dialogues = self.load_dialogues(split)
        samples = []

        for diag in dialogues:
            conv_id = diag.get('conversationId')
            initiator = diag.get('initiatorWorkerId') # Seeker
            respondent = diag.get('respondentWorkerId') # Recommender
            messages = diag.get('messages', [])

            history = []
            for msg in messages:
                sender = msg.get('senderWorkerId')
                raw_text = msg.get('text', '').strip()
                # Thay thế mã @12345 bằng tên phim thực tế nếu có
                def replace_id(match):
                    mid = match.group(1)
                    return self.movie_id2name.get(mid, f"Movie_{mid}")

                cleaned_text = re.sub(r'@(\d+)', replace_id, raw_text)

                if sender == respondent and history:
                    # Đây là lượt trả lời của Recommender
                    samples.append({
                        'conversation_id': conv_id,
                        'context': list(history[-4:]), # Lấy 4 lượt gần nhất
                        'query': history[-1]['text'],
                        'reference_response': cleaned_text,
                        'movie_mentions': diag.get('movieMentions', {})
                    })
                    if len(samples) >= max_samples:
                        return samples

                role = "User" if sender == initiator else "Assistant"
                history.append({'role': role, 'text': cleaned_text})

        return samples


if __name__ == '__main__':
    loader = DataLoaderReDial()
    samples = loader.extract_evaluation_samples(max_samples=5)
    print(f"Loaded {len(samples)} evaluation samples from ReDial.")
    for i, s in enumerate(samples[:2], 1):
        print(f"\n--- Sample {i} ---")
        print("Query:", s['query'])
        print("Ref Response:", s['reference_response'])
