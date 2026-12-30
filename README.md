# Lung Disease Classification

Chest X-ray scans are among the most accessible sources for studying lung disease. This project is developing a web application that segments lung regions and predicts three grouped finding labels from the NIH ChestX-ray14 dataset.

## Directory Structure

```text
.
├── .github/workflows/       # CI/CD workflows
├── nginx/                   # Reverse proxy configuration
├── services/
│   ├── backend/             # Backend API and database integration
│   ├── classification-api/  # Image classification API
│   ├── frontend/            # Web interface
│   └── segmentation-api/    # U-Net lung segmentation API
├── docker-compose.yml       # Local and server service orchestration
└── README.md
```

## Technologies Used

- **Application & Services:**
  - **Frontend:** HTML, CSS, JavaScript
  - **Backend Services:** FastAPI, Python
  - **Database:** MySQL
  - **Containers:** Docker, Docker Compose
- **Infrastructure:** 
    - CI/CD with GitHub Actions and a self-hosted runner
    - Self-hosted a Ubuntu Server 26.04 LTS VM
    - Cloudflare Tunnel (`cloudflared`) for public access
    - Nginx reverse proxy for request routing
    
## Dataset
Two public datasets are used, and each has what the other lacks:
 
| Dataset | Provides | Lacks | Used for |
|---|---|---|---|
| [Chest X-ray Masks and Labels](https://www.kaggle.com/datasets/stevezeyuzhang/chest-xray-masks-and-labels) (Montgomery + Shenzhen) | Lung masks drawn by radiologists | Labels relevant to this task (the original tuberculosis labels are not used) | Training lung segmentation |
| [NIH ChestX-ray14](https://www.kaggle.com/datasets/nih-chest-xrays/data) | Disease labels for 112,120 chest X-rays | Lung masks | Training the three-group multi-label classifier |
 
### Pipeline
 
1. **Train segmentation.** A U-Net is trained on 704 image–mask pairs (Montgomery 138, Shenzhen 566) to predict a lung mask.
2. **Prepare NIH crops and labels.** The benchmark uses 60,385 images split by patient. Frozen U-Net produces lung crops. The benchmark falls back to full images when segmentation fails. The application rejects invalid segmentation results.
3. **Train classification.** DenseNet-121 with weighted BCE reached a validation Macro-AUC of 0.7620 at epoch 7 and a test Macro-AUC of 0.7422 on 6,455 images in the [five-model benchmark](https://www.kaggle.com/code/lexuanbavu/pbl6-all-models-benchmark-60385?scriptVersionId=385445701).
4. **Inference.** Segmentation sends the unmasked crop to ONNX Runtime. The classifier applies sigmoid independently to three logits and compares each score with validation thresholds for Warning and Critical.
```text
Masks dataset ──► U-Net (lung segmentation)
                        │  frozen, used as preprocessing
NIH X-rays ─────────────┴──► lung crops + 3 grouped labels ──► DenseNet-121
 
Serving:  upload ──► segmentation ──► lung crop ──► DenseNet-121 (ONNX) ──► 3 group probabilities
```
 
NIH labels are mined automatically from radiology reports and may be noisy. Warning targets at least 90% validation sensitivity, with test specificity ranging from 11.1% to 36.5%. Critical maximizes Youden's J on validation. These thresholds do not establish clinical severity.

### Classification model files

Copy both `densenet121_bce_best.onnx` and `densenet121_bce_best.onnx.data` from the [benchmark output](https://www.kaggle.com/code/lexuanbavu/pbl6-all-models-benchmark-60385/output) into `services/classification-api/weights/` before starting Compose. Keep their original names. See the [model notes](services/classification-api/weights/densenet121_bce_best.txt) for preprocessing, thresholds and local tests.


## ⚠️ Medical Disclaimer

This project is for educational and reference purposes only. The results do not replace professional diagnosis or medical advice. Please consult a healthcare provider for an accurate assessment.
