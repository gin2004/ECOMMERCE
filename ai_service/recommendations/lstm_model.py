"""
Behavior sequence model — pure numpy/scikit-learn implementation.
No torch/tensorflow required.

Uses a sliding-window n-gram approach:
  - Encode product sequences weighted by action type
  - Train a SGDClassifier (online linear model) to predict next product
  - Fast, lightweight, works well for cold-start recommendation

Action weights:
  VIEWED        → 1 repeat
  ADDED_TO_CART → 2 repeats
  PURCHASED     → 3 repeats
"""

import os
import json
import pickle
import logging
import numpy as np
from django.conf import settings

logger = logging.getLogger(__name__)

ACTION_WEIGHT = {"VIEWED": 1, "ADDED_TO_CART": 2, "PURCHASED": 3}
SEQ_LEN = 10  # context window


def _model_path():
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    return os.path.join(settings.MODEL_DIR, "behavior_model.pkl")


def _vocab_path():
    os.makedirs(settings.MODEL_DIR, exist_ok=True)
    return os.path.join(settings.MODEL_DIR, "product_vocab.json")


def _build_sequence(behavior_records, vocab):
    """Encode behavior records into a weighted integer sequence."""
    sequence = []
    for r in behavior_records:
        pid_enc = vocab.get(str(r.get("product_id", "")), 0)
        weight = ACTION_WEIGHT.get(r.get("action", "VIEWED"), 1)
        sequence.extend([pid_enc] * weight)
    return sequence


def _sequence_to_features(window):
    """Convert a fixed-length window into a feature vector (one-hot-ish bag)."""
    return np.array(window, dtype=np.float32)


def build_dataset(behavior_records):
    product_ids = list({str(r["product_id"]) for r in behavior_records})
    vocab = {pid: idx + 1 for idx, pid in enumerate(product_ids)}
    vocab_size = len(vocab) + 1

    sequence = _build_sequence(behavior_records, vocab)

    X, y = [], []
    for i in range(len(sequence) - SEQ_LEN):
        window = sequence[i: i + SEQ_LEN]
        target = sequence[i + SEQ_LEN]
        X.append(window)
        y.append(target)

    return np.array(X, dtype=np.float32), np.array(y, dtype=np.int32), vocab, vocab_size


def train(behavior_records):
    """Train model on behavior records and persist to disk."""
    from sklearn.linear_model import SGDClassifier
    from sklearn.preprocessing import LabelEncoder

    if len(behavior_records) < SEQ_LEN + 5:
        logger.warning("Not enough data to train behavior model")
        return None

    X, y, vocab, vocab_size = build_dataset(behavior_records)
    if len(X) == 0:
        return None

    # Filter classes with at least 1 sample
    unique_classes = np.unique(y)
    if len(unique_classes) < 2:
        logger.warning("Need at least 2 distinct target classes")
        return None

    clf = SGDClassifier(
        loss="modified_huber",
        max_iter=100,
        tol=1e-3,
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X, y)

    with open(_model_path(), "wb") as f:
        pickle.dump(clf, f)
    with open(_vocab_path(), "w") as f:
        json.dump(vocab, f)

    logger.info(f"Behavior model trained: {len(X)} samples, vocab_size={vocab_size}")
    return clf


def predict(user_behavior_sequence, top_k=5):
    """
    user_behavior_sequence: list of {product_id, action}
    Returns list of predicted product_ids (strings), top_k.
    """
    model_file = _model_path()
    vocab_file = _vocab_path()

    if not os.path.exists(model_file) or not os.path.exists(vocab_file):
        logger.warning("Behavior model not trained yet — skipping LSTM boost")
        return []

    try:
        with open(model_file, "rb") as f:
            clf = pickle.load(f)
        with open(vocab_file) as f:
            vocab = json.load(f)
        reverse_vocab = {v: k for k, v in vocab.items()}

        sequence = [vocab.get(str(r["product_id"]), 0)
                    for r in user_behavior_sequence[-SEQ_LEN:]]
        if len(sequence) < SEQ_LEN:
            sequence = [0] * (SEQ_LEN - len(sequence)) + sequence

        X = np.array([sequence], dtype=np.float32)

        # Get probability estimates for all classes
        probs = clf.predict_proba(X)[0]
        classes = clf.classes_

        top_indices = np.argsort(probs)[::-1][:top_k]
        results = []
        for i in top_indices:
            class_id = int(classes[i])
            if class_id in reverse_vocab:
                results.append(reverse_vocab[class_id])
        return results

    except Exception as e:
        logger.error(f"Behavior model predict error: {e}")
        return []
