"""Optional compact PyTorch/Keras entity-embedding examples; not required by core."""
import numpy as np


def train_torch_embedding_classifier(numeric, gateway_ids, method_ids, merchant_ids, y, epochs=5):
    """Train a small entity-embedding model using integer-coded categorical IDs."""
    try:
        import torch
        from torch import nn
    except ImportError as exc:
        raise RuntimeError("Install PyTorch: pip install torch") from exc

    numeric = torch.tensor(np.asarray(numeric), dtype=torch.float32)
    gateway_ids = torch.tensor(np.asarray(gateway_ids), dtype=torch.long)
    method_ids = torch.tensor(np.asarray(method_ids), dtype=torch.long)
    merchant_ids = torch.tensor(np.asarray(merchant_ids), dtype=torch.long)
    y = torch.tensor(np.asarray(y), dtype=torch.float32).reshape(-1, 1)

    class FraudNet(nn.Module):
        def __init__(self, numeric_dim, gateway_count, method_count, merchant_count):
            super().__init__()
            self.gateway_embedding = nn.Embedding(max(1, gateway_count), 3)
            self.method_embedding = nn.Embedding(max(1, method_count), 2)
            self.merchant_embedding = nn.Embedding(max(1, merchant_count), 8)
            self.layers = nn.Sequential(
                nn.Linear(numeric_dim + 13, 32), nn.ReLU(),
                nn.Linear(32, 16), nn.ReLU(), nn.Linear(16, 1)
            )

        def forward(self, x, g, m, merchant):
            features = torch.cat([
                x, self.gateway_embedding(g), self.method_embedding(m),
                self.merchant_embedding(merchant)
            ], dim=1)
            return self.layers(features)

    model = FraudNet(numeric.shape[1], int(gateway_ids.max()) + 1,
                     int(method_ids.max()) + 1, int(merchant_ids.max()) + 1)
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_fn = nn.BCEWithLogitsLoss()
    for _ in range(epochs):
        optimizer.zero_grad()
        loss = loss_fn(model(numeric, gateway_ids, method_ids, merchant_ids), y)
        loss.backward()
        optimizer.step()
    return model, float(loss.detach())


def build_keras_embedding_classifier(numeric_dim, gateway_count, method_count, merchant_count):
    try:
        from tensorflow import keras
    except ImportError as exc:
        raise RuntimeError("Install TensorFlow: pip install tensorflow") from exc

    numeric = keras.Input(shape=(numeric_dim,), name="numeric")
    gateway = keras.Input(shape=(1,), dtype="int32", name="gateway")
    method = keras.Input(shape=(1,), dtype="int32", name="method")
    merchant = keras.Input(shape=(1,), dtype="int32", name="merchant")
    g = keras.layers.Flatten()(keras.layers.Embedding(gateway_count, 3)(gateway))
    m = keras.layers.Flatten()(keras.layers.Embedding(method_count, 2)(method))
    mer = keras.layers.Flatten()(keras.layers.Embedding(merchant_count, 8)(merchant))
    x = keras.layers.Concatenate()([numeric, g, m, mer])
    x = keras.layers.Dense(32, activation="relu")(x)
    x = keras.layers.Dense(16, activation="relu")(x)
    output = keras.layers.Dense(1, activation="sigmoid")(x)
    model = keras.Model(
        inputs={"numeric": numeric, "gateway": gateway, "method": method, "merchant": merchant},
        outputs=output
    )
    model.compile(optimizer="adam", loss="binary_crossentropy", metrics=["AUC"])
    return model
