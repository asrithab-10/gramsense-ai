# GramSense AI - Machine Learning Models

This directory contains ML model training, deployment, and inference code for GramSense AI.

## Directory Structure

```
ml/
├── data/                    # Training data and synthetic data generators
│   ├── synthetic/          # Synthetic data generation scripts
│   └── real/               # Real ICRISAT data processing (when available)
├── models/                  # Model training scripts
│   ├── yield_predictor/    # Random Forest crop yield predictor
│   ├── water_predictor/    # Physics-informed NN for water consumption
│   └── income_predictor/   # Ensemble income predictor
├── deployment/              # SageMaker deployment scripts
├── inference/               # Inference code for production
└── notebooks/               # Jupyter notebooks for experimentation
```

## Models

### 1. Crop Yield Predictor (Random Forest)
- **Model**: Random Forest Regressor with 100 trees
- **Input Features**: Soil properties, weather, management practices, historical yields
- **Output**: Predicted yield in tons/hectare
- **Training Data**: 50,000+ samples from ICRISAT or synthetic data
- **Performance Target**: R² ≥ 0.75, MAPE ≤ 25%

### 2. Water Consumption Predictor (Physics-Informed NN)
- **Model**: Neural network with FAO crop water requirement equations
- **Output**: Total water consumption in million liters
- **Training Data**: 10,000+ observations

### 3. Income Predictor (Ensemble)
- **Model**: Linear Regression + Gradient Boosting ensemble
- **Output**: Gross income in lakhs INR

## AWS SageMaker Integration

All models are trained and deployed using AWS SageMaker:
- Training jobs use SageMaker training instances
- Models are stored in S3 with versioning
- Inference via SageMaker real-time endpoints
- Model monitoring with SageMaker Model Monitor

## Getting Started

### Development with Synthetic Data

For development and testing, use synthetic data generators:

```bash
# Generate synthetic training data
python ml/data/synthetic/generate_yield_data.py --samples 50000 --output ml/data/synthetic/yield_training_data.csv

# Train model locally
python ml/models/yield_predictor/train_local.py

# Train on SageMaker
python ml/models/yield_predictor/train_sagemaker.py
```

### Production with Real ICRISAT Data

When real ICRISAT data is available:

```bash
# Process ICRISAT data
python ml/data/real/process_icrisat_data.py --input /path/to/icrisat --output ml/data/real/yield_training_data.csv

# Train on SageMaker with real data
python ml/models/yield_predictor/train_sagemaker.py --data-source real
```

## Environment Variables

Required AWS credentials and configuration:
- `AWS_REGION`: AWS region (default: ap-south-1)
- `AWS_S3_BUCKET`: S3 bucket for model artifacts
- `SAGEMAKER_ROLE_ARN`: IAM role for SageMaker execution

## Model Versioning

Models are versioned in S3:
- `s3://{bucket}/models/yield-predictor/v1.0/model.tar.gz`
- `s3://{bucket}/models/yield-predictor/v1.1/model.tar.gz`

## Monitoring

Model performance metrics are tracked in CloudWatch:
- Training metrics: R², MAPE, training time
- Inference metrics: latency, throughput, error rate
- Model drift: prediction distribution changes
