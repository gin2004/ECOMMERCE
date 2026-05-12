"""
Deep Learning Behavior Prediction - PyTorch Implementation
Supports RNN, LSTM, BiLSTM models trained on Google Colab

Action weights:
  VIEWED        → 1 repeat
  ADDED_TO_CART → 2 repeats
  PURCHASED     → 3 repeats
"""

import os
import json
import logging
import numpy as np
import torch
import torch.nn as nn
from django.conf import settings

logger = logging.getLogger(__name__)

ACTION_WEIGHT = {"VIEWED": 1, "ADDED_TO_CART": 2, "PURCHASED": 3}
SEQ_LEN = 10
device = torch.device('cpu')  # Use CPU in production

# ── Model Architectures ──────────────────────────────────────────────────────

class RNNModel(nn.Module):
    """Simple RNN model."""
    def __init__(self, vocab_size, embedding_dim=64, hidden_dim=128, num_layers=2):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding_dim, padding_idx=0)
        self.rnn = nn.RNN(embedding_dim, hidden_dim, num_layers, batch_first=True)
        self.fc = nn.Linear(hidden_dim, vocab_size)
        self.dropout = nn.Dropout(0.3)
    
    def forward(self, x):
        embedded = self.embedding(x)
        output, hidden = self.rnn(embedded)
        output = self.dropout(output[:, -1, :])
        return self.fc(output)

class LSTMModel(nn.Module):
    """LSTM model."""
    def __init__(self, vocab_size, embedding_dim=64, hidden_dim=128, num_layers=2):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding_dim, padding_idx=0)
        self.lstm = nn.LSTM(embedding_dim, hidden_dim, num_layers, 
                           batch_first=True, dropout=0.3)
        self.fc = nn.Linear(hidden_dim, vocab_size)
        self.dropout = nn.Dropout(0.3)
    
    def forward(self, x):
        embedded = self.embedding(x)
        output, (hidden, cell) = self.lstm(embedded)
        output = self.dropout(output[:, -1, :])
        return self.fc(output)

class BiLSTMModel(nn.Module):
    """Bidirectional LSTM model."""
    def __init__(self, vocab_size, embedding_dim=64, hidden_dim=128, num_layers=2):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, embedding_dim, padding_idx=0)
        self.bilstm = nn.LSTM(embedding_dim, hidden_dim, num_layers,
                             batch_first=True, dropout=0.3, bidirectional=True)
        self.fc = nn.Linear(hidden_dim * 2, vocab_size)
        self.dropout = nn.Dropout(0.3)
    
    def forward(self, x):
        embedded = self.embedding(x)
        output, (hidden, cell) = self.bilstm(embedded)
        output = self.dropout(output[:, -1, :])
        return self.fc(output)

# ── Helper Functions ──────────────────────────────────────────────────────────

def _model_path():
    return os.path.join(settings.MODEL_DIR, "behavior_model.pth")

def _config_path():
    return os.path.join(settings.MODEL_DIR, "model_config.json")

def _vocab_path():
    return os.path.join(settings.MODEL_DIR, "product_vocab.json")

# ── Prediction ────────────────────────────────────────────────────────────────

_cached_model = None
_cached_vocab = None
_cached_reverse_vocab = None

def predict(user_behavior_sequence, top_k=5):
    """
    Predict next products using trained deep learning model.
    
    Args:
        user_behavior_sequence: List of behavior dicts [
            {'product_id': 'prod_1', 'action': 'VIEWED'},
            ...
        ]
        top_k: Number of predictions
        
    Returns:
        List of product_ids: ['prod_5', 'prod_3', ...]
    """
    global _cached_model, _cached_vocab, _cached_reverse_vocab
    
    model_file = _model_path()
    config_file = _config_path()
    vocab_file = _vocab_path()
    
    # Check files exist
    if not all(os.path.exists(f) for f in [model_file, config_file, vocab_file]):
        logger.warning("Model files not found - skipping LSTM predictions")
        return []
    
    try:
        # Load vocab (cached)
        if _cached_vocab is None:
            with open(vocab_file) as f:
                _cached_vocab = json.load(f)
            _cached_reverse_vocab = {v: k for k, v in _cached_vocab.items()}
        
        # Load model (cached)
        if _cached_model is None:
            with open(config_file) as f:
                config = json.load(f)
            
            # Create model architecture
            model_type = config['model_type']
            vocab_size = config['vocab_size']
            
            if model_type == 'RNN':
                model = RNNModel(vocab_size)
            elif model_type == 'LSTM':
                model = LSTMModel(vocab_size)
            elif model_type == 'BiLSTM':
                model = BiLSTMModel(vocab_size)
            else:
                raise ValueError(f"Unknown model type: {model_type}")
            
            # Load weights
            model.load_state_dict(torch.load(model_file, map_location=device))
            model.eval()
            _cached_model = model
            
            logger.info(f"Loaded {model_type} model (accuracy: {config.get('test_accuracy', 0):.2f}%)")
        
        # Encode sequence with action weights
        sequence = []
        for r in user_behavior_sequence[-50:]:  # Use last 50 behaviors
            prod_id = str(r.get("product_id", ""))
            action = r.get("action", "VIEWED")
            weight = ACTION_WEIGHT.get(action, 1)
            
            if prod_id in _cached_vocab:
                encoded = _cached_vocab[prod_id]
                sequence.extend([encoded] * weight)
        
        # Take last SEQ_LEN items
        sequence = sequence[-SEQ_LEN:]
        
        # Pad if needed
        if len(sequence) < SEQ_LEN:
            sequence = [0] * (SEQ_LEN - len(sequence)) + sequence
        
        # Predict
        with torch.no_grad():
            X = torch.LongTensor([sequence]).to(device)
            outputs = _cached_model(X)
            probs = torch.softmax(outputs, dim=1)[0]
        
        # Get top-k
        top_probs, top_indices = torch.topk(probs, min(top_k * 2, len(probs)))
        
        results = []
        for idx in top_indices:
            prod_idx = idx.item()
            if prod_idx in _cached_reverse_vocab:
                prod_id = _cached_reverse_vocab[prod_idx]
                # Skip if already in recent sequence (avoid recommending same products)
                if prod_id not in [r.get("product_id") for r in user_behavior_sequence[-10:]]:
                    results.append(prod_id)
                    if len(results) >= top_k:
                        break
        
        return results
    
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        return []


# ── Training (placeholder - train on Colab) ──────────────────────────────────

def train(behavior_records):
    """
    Training is done on Google Colab with GPU.
    This function is kept for API compatibility.
    
    To train:
    1. Export data: python export_training_data.py
    2. Upload to Google Colab
    3. Run training notebook
    4. Download model files to models/
    """
    logger.warning("Training should be done on Google Colab with GPU")
    logger.info("Use export_training_data.py to export data, then train on Colab")
    return None
