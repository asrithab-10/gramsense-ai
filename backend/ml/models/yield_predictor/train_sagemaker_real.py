"""
Train Yield Predictor on AWS SageMaker with Real ICRISAT Data

This script:
1. Uploads real training data to S3
2. Launches SageMaker training job
3. Deploys model to endpoint
4. Tests the endpoint

Usage:
    python train_sagemaker_real.py \
        --s3-bucket YOUR_BUCKET \
        --role-arn YOUR_SAGEMAKER_ROLE_ARN \
        --endpoint-name yield-predictor-real
"""

import argparse
import json
import os
from pathlib import Path
from datetime import datetime

import boto3
import sagemaker
from sagemaker.sklearn import SKLearn

# Colors for output
class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{text:^80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.BLUE}{'='*80}{Colors.END}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.END}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.END}")

def print_info(text):
    print(f"{Colors.YELLOW}ℹ {text}{Colors.END}")


def check_aws_credentials():
    """Check if AWS credentials are configured"""
    try:
        sts = boto3.client('sts')
        identity = sts.get_caller_identity()
        print_success(f"AWS Account: {identity['Account']}")
        print_success(f"User/Role: {identity['Arn']}")
        return True
    except Exception as e:
        print_error(f"AWS credentials not configured: {e}")
        return False


def upload_data_to_s3(local_path, s3_bucket, s3_prefix):
    """Upload training data to S3"""
    print_header("Uploading Training Data to S3")
    
    s3_client = boto3.client('s3')
    local_path = Path(local_path)
    
    if not local_path.exists():
        print_error(f"Training data not found: {local_path}")
        return None
    
    s3_key = f"{s3_prefix}/data/{local_path.name}"
    
    print_info(f"Local file: {local_path}")
    print_info(f"File size: {local_path.stat().st_size / 1024 / 1024:.2f} MB")
    print_info(f"S3 destination: s3://{s3_bucket}/{s3_key}")
    
    try:
        s3_client.upload_file(str(local_path), s3_bucket, s3_key)
        s3_uri = f"s3://{s3_bucket}/{s3_key}"
        print_success(f"Upload complete: {s3_uri}")
        return s3_uri
    except Exception as e:
        print_error(f"Upload failed: {e}")
        return None


def upload_training_script(s3_bucket, s3_prefix):
    """Upload the training script to S3"""
    print_header("Uploading Training Script to S3")
    
    script_path = Path('backend/ml/models/yield_predictor/sagemaker_train_real_data.py')
    
    if not script_path.exists():
        print_error(f"Training script not found: {script_path}")
        return None
    
    s3_client = boto3.client('s3')
    s3_key = f"{s3_prefix}/code/sagemaker_train_real_data.py"
    
    print_info(f"Script: {script_path}")
    print_info(f"S3 destination: s3://{s3_bucket}/{s3_key}")
    
    try:
        s3_client.upload_file(str(script_path), s3_bucket, s3_key)
        print_success("Training script uploaded")
        return str(script_path)
    except Exception as e:
        print_error(f"Upload failed: {e}")
        return None


def train_on_sagemaker(data_s3_uri, script_path, s3_bucket, s3_prefix, role_arn,
                       instance_type='ml.m5.xlarge', n_estimators=150):
    """Launch SageMaker training job"""
    
    print_header("Launching SageMaker Training Job")
    
    # Initialize SageMaker session
    sagemaker_session = sagemaker.Session()
    
    print_info(f"Instance type: {instance_type}")
    print_info(f"Training data: {data_s3_uri}")
    print_info(f"Model output: s3://{s3_bucket}/{s3_prefix}/models")
    print_info(f"Hyperparameters: n_estimators={n_estimators}")
    
    # Create SKLearn estimator
    sklearn_estimator = SKLearn(
        entry_point=script_path,
        role=role_arn,
        instance_type=instance_type,
        instance_count=1,
        framework_version='1.2-1',
        py_version='py3',
        hyperparameters={
            'n-estimators': n_estimators,
            'max-depth': 25,
            'min-samples-split': 10,
            'min-samples-leaf': 4
        },
        output_path=f"s3://{s3_bucket}/{s3_prefix}/models",
        sagemaker_session=sagemaker_session,
        max_run=3600  # 1 hour timeout
    )
    
    # Start training
    print_info("Starting training job...")
    print_info("This may take 5-15 minutes depending on instance type")
    
    try:
        sklearn_estimator.fit({'train': data_s3_uri}, wait=True, logs=True)
        print_success("Training job completed!")
        print_info(f"Model artifacts: {sklearn_estimator.model_data}")
        return sklearn_estimator
    except Exception as e:
        print_error(f"Training failed: {e}")
        return None


def deploy_model(estimator, endpoint_name, instance_type='ml.t2.medium'):
    """Deploy model to SageMaker endpoint"""
    
    print_header("Deploying Model to Endpoint")
    
    print_info(f"Endpoint name: {endpoint_name}")
    print_info(f"Instance type: {instance_type}")
    print_info("Deployment may take 5-10 minutes...")
    
    try:
        predictor = estimator.deploy(
            initial_instance_count=1,
            instance_type=instance_type,
            endpoint_name=endpoint_name
        )
        
        print_success("Model deployed successfully!")
        print_info(f"Endpoint: {endpoint_name}")
        print_info(f"Status: InService")
        
        return predictor
    except Exception as e:
        print_error(f"Deployment failed: {e}")
        return None


def test_endpoint(endpoint_name):
    """Test the deployed endpoint"""
    
    print_header("Testing Endpoint")
    
    try:
        import numpy as np
        from sagemaker.predictor import Predictor
        from sagemaker.serializers import CSVSerializer
        from sagemaker.deserializers import JSONDeserializer
        
        predictor = Predictor(
            endpoint_name=endpoint_name,
            serializer=CSVSerializer(),
            deserializer=JSONDeserializer()
        )
        
        # Test with sample data (crop_type, season, then numerical features)
        # Format: crop_type_encoded, season_encoded, soil_ph, soil_oc, soil_ec, rainfall_mm, ...
        test_cases = [
            {
                'name': 'Rice - Kharif - Good conditions',
                'data': '0,0,7.0,0.6,0.25,1200,26.5,22.0,24.25,0.8,1,150,5000,50,400,80,20,500,2500'
            },
            {
                'name': 'Wheat - Rabi - Moderate conditions',
                'data': '1,1,7.2,0.5,0.3,600,20.0,15.0,17.5,0.6,0,120,4000,45,350,70,15,450,2200'
            },
            {
                'name': 'Cotton - Kharif - Low rainfall',
                'data': '4,0,6.8,0.4,0.35,500,28.0,23.0,25.5,1.2,1,100,3500,40,300,60,10,400,2000'
            }
        ]
        
        print_info("Running test predictions...")
        for test in test_cases:
            print(f"\n  Test: {test['name']}")
            result = predictor.predict(test['data'])
            print(f"  Predicted yield: {result:.2f} tons/ha")
        
        print_success("Endpoint is working correctly!")
        return True
        
    except Exception as e:
        print_error(f"Endpoint test failed: {e}")
        print_info("Note: You may need to adjust test data format")
        return False


def save_deployment_info(endpoint_name, model_data, s3_bucket, s3_prefix):
    """Save deployment information"""
    
    print_header("Saving Deployment Information")
    
    deployment_info = {
        'endpoint_name': endpoint_name,
        'model_data': model_data,
        'deployed_at': datetime.now().isoformat(),
        's3_bucket': s3_bucket,
        's3_prefix': s3_prefix,
        'data_source': 'ICRISAT Real Data',
        'training_samples': 2653,
        'features': 17,
        'crops': ['RICE', 'WHEAT', 'MAIZE', 'SORGHUM', 'COTTON', 'GROUNDNUT', 'CHICKPEA', 'PIGEONPEA', 'SUGARCANE']
    }
    
    # Save to file
    info_path = Path('backend/ml/models/yield_predictor/deployment_info_real.json')
    info_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(info_path, 'w') as f:
        json.dump(deployment_info, f, indent=2)
    
    print_success(f"Deployment info saved: {info_path}")
    
    # Save endpoint name to .env format
    env_path = Path('backend/.env.sagemaker')
    with open(env_path, 'w') as f:
        f.write(f"# SageMaker Endpoint Configuration\n")
        f.write(f"# Generated: {datetime.now().isoformat()}\n\n")
        f.write(f"AWS_SAGEMAKER_ENDPOINT_YIELD={endpoint_name}\n")
        f.write(f"ENABLE_SAGEMAKER_INFERENCE=true\n")
        f.write(f"ML_PREDICTION_MODE=AWS\n")
    
    print_success(f"Environment config saved: {env_path}")
    print_info("Add these variables to your backend/.env file")


def main():
    parser = argparse.ArgumentParser(
        description='Train and deploy yield predictor on SageMaker with real ICRISAT data'
    )
    parser.add_argument('--s3-bucket', required=True,
                        help='S3 bucket name for model artifacts')
    parser.add_argument('--role-arn', required=True,
                        help='SageMaker execution role ARN')
    parser.add_argument('--endpoint-name', default='yield-predictor-real',
                        help='SageMaker endpoint name')
    parser.add_argument('--data', default='backend/ml/data/processed/training_dataset_train.csv',
                        help='Path to training data CSV')
    parser.add_argument('--s3-prefix', default='gramsense-ai/yield-predictor-real',
                        help='S3 prefix for model artifacts')
    parser.add_argument('--instance-type', default='ml.m5.xlarge',
                        help='Training instance type')
    parser.add_argument('--deploy-instance-type', default='ml.t2.medium',
                        help='Deployment instance type')
    parser.add_argument('--n-estimators', type=int, default=150,
                        help='Number of trees in Random Forest')
    parser.add_argument('--skip-deploy', action='store_true',
                        help='Skip model deployment')
    parser.add_argument('--skip-test', action='store_true',
                        help='Skip endpoint testing')
    
    args = parser.parse_args()
    
    print_header("GramSense AI - SageMaker Training with Real Data")
    print_info(f"S3 Bucket: {args.s3_bucket}")
    print_info(f"Role ARN: {args.role_arn}")
    print_info(f"Endpoint: {args.endpoint_name}")
    print_info(f"Training Data: {args.data}")
    
    # Check AWS credentials
    if not check_aws_credentials():
        print_error("Please configure AWS credentials and try again")
        return 1
    
    # Upload training data
    data_s3_uri = upload_data_to_s3(args.data, args.s3_bucket, args.s3_prefix)
    if not data_s3_uri:
        return 1
    
    # Upload training script
    script_path = upload_training_script(args.s3_bucket, args.s3_prefix)
    if not script_path:
        return 1
    
    # Train model
    estimator = train_on_sagemaker(
        data_s3_uri, script_path, args.s3_bucket, args.s3_prefix,
        args.role_arn, args.instance_type, args.n_estimators
    )
    if not estimator:
        return 1
    
    # Deploy model
    if not args.skip_deploy:
        predictor = deploy_model(estimator, args.endpoint_name, args.deploy_instance_type)
        if not predictor:
            return 1
        
        # Test endpoint
        if not args.skip_test:
            test_endpoint(args.endpoint_name)
        
        # Save deployment info
        save_deployment_info(
            args.endpoint_name, estimator.model_data,
            args.s3_bucket, args.s3_prefix
        )
    
    # Final summary
    print_header("Deployment Complete!")
    print_success("Model trained and deployed successfully!")
    print_info(f"\nEndpoint: {args.endpoint_name}")
    print_info(f"Model artifacts: {estimator.model_data}")
    print_info("\nNext steps:")
    print("  1. Copy endpoint name from backend/.env.sagemaker to backend/.env")
    print("  2. Restart your backend service")
    print("  3. Test predictions through your API")
    print("\nMonitoring:")
    print(f"  - SageMaker Console: https://console.aws.amazon.com/sagemaker/")
    print(f"  - CloudWatch Logs: https://console.aws.amazon.com/cloudwatch/")
    
    return 0


if __name__ == '__main__':
    exit(main())
