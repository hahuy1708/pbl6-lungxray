from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort


GROUPS = (
    {
        "id": "g1",
        "name": "Mass / Nodule",
        "conditions": ["Mass", "Nodule"],
        "threshold": 0.073974609375,
        "critical_threshold": 0.1800537109375,
    },
    {
        "id": "g2",
        "name": "Pleural / Air-space findings",
        "conditions": [
            "Atelectasis",
            "Effusion",
            "Pleural_Thickening",
            "Pneumothorax",
        ],
        "threshold": 0.1385498046875,
        "critical_threshold": 0.29443359375,
    },
    {
        "id": "g3",
        "name": "Other findings",
        "conditions": [
            "Consolidation",
            "Infiltration",
            "Pneumonia",
            "Edema",
            "Emphysema",
            "Fibrosis",
            "Cardiomegaly",
            "Hernia",
        ],
        "threshold": 0.263671875,
        "critical_threshold": 0.4189453125,
    },
)

IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)[:, None, None]
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)[:, None, None]


def prediction(group: dict, probability: float) -> dict:
    flagged = probability >= group["threshold"]
    level = "warning" if flagged else "below"
    if probability >= group["critical_threshold"]:
        level = "critical"
    return {**group, "probability": probability, "flagged": flagged, "level": level}


class LungFindingClassifier:
    """DenseNet-121 trained with weighted BCE on U-Net lung crops."""

    def __init__(self, weights_path: str | Path):
        self.session = ort.InferenceSession(str(weights_path), providers=["CPUExecutionProvider"])

    @staticmethod
    def prepare_input(image_bytes: bytes) -> np.ndarray:
        """Match notebook evaluation preprocessing for a pre-segmented crop."""
        if not image_bytes:
            raise ValueError("Tệp ảnh rỗng")
        try:
            image = cv2.imdecode(
                np.frombuffer(image_bytes, dtype=np.uint8), cv2.IMREAD_GRAYSCALE
            )
        except cv2.error as exc:
            raise ValueError("File không phải ảnh PNG/JPEG hợp lệ") from exc
        if image is None:
            raise ValueError("File không phải ảnh PNG/JPEG hợp lệ")

        image = cv2.resize(image, (224, 224), interpolation=cv2.INTER_AREA)
        gray = image.astype(np.float32) / 255.0
        return ((gray - IMAGENET_MEAN) / IMAGENET_STD)[None, ...]

    def predict(self, image_bytes: bytes) -> dict:
        tensor = self.prepare_input(image_bytes)
        logits = self.session.run(["output"], {"input": tensor})[0]
        if logits.shape != (1, len(GROUPS)) or not np.isfinite(logits).all():
            raise RuntimeError("DenseNet-121 trả về logits không hợp lệ")
        probabilities = (1 / (1 + np.exp(-logits[0]))).tolist()

        return {
            "model": "densenet121_crop_bce",
            "task": "three_group_multi_label",
            "predictions": [prediction(g, p) for g, p in zip(GROUPS, probabilities)],
        }
