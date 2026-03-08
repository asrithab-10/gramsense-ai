"""
CloudWatch Metrics Tracking for ML Models

Publishes model performance metrics to CloudWatch for monitoring:
- Training metrics (R², MAPE, RMSE)
- Inference metrics (latency, throughput, errors)
- Model drift metrics
- Data quality metrics
"""

import argparse
import json
import logging
from datetime import datetime
from typing import Dict, Any, List

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)


class CloudWatchMetricsPublisher:
    """Publish ML model metrics to CloudWatch"""
    
    def __init__(self, region='ap-south-1', namespace='GramSenseAI/ML'):
        self.cloudwatch = boto3.client('cloudwatch', region_name=region)
        self.namespace = namespace
    
    def publish_training_metrics(
        self,
        model_name: str,
        model_version: str,
        metrics: Dict[str, float],
        dimensions: Dict[str, str] = None
    ):
        """
        Publish training metrics to CloudWatch
        
        Args:
            model_name: Name of the model (e.g., 'yield-predictor')
            model_version: Model version (e.g., 'v1.0')
            metrics: Dict of metric names and values (r2, mape, rmse)
            dimensions: Additional dimensions for metrics
        """
        try:
            base_dimensions = [
                {'Name': 'ModelName', 'Value': model_name},
                {'Name': 'ModelVersion', 'Value': model_version},
                {'Name': 'Stage', 'Value': 'Training'}
            ]
            
            if dimensions:
                base_dimensions.extend([
                    {'Name': k, 'Value': v} for k, v in dimensions.items()
                ])
            
            metric_data = []
            
            for metric_name, value in metrics.items():
                metric_data.append({
                    'MetricName': metric_name,
                    'Value': float(value),
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': base_dimensions
                })
            
            # Publish metrics
            self.cloudwatch.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
            logger.info(f"Published {len(metric_data)} training metrics for {model_name}")
            
        except ClientError as e:
            logger.error(f"Failed to publish training metrics: {str(e)}")
            raise
    
    def publish_inference_metrics(
        self,
        endpoint_name: str,
        latency_ms: float,
        success: bool,
        prediction_value: float = None
    ):
        """
        Publish inference metrics to CloudWatch
        
        Args:
            endpoint_name: SageMaker endpoint name
            latency_ms: Inference latency in milliseconds
            success: Whether inference succeeded
            prediction_value: Predicted value (optional)
        """
        try:
            dimensions = [
                {'Name': 'EndpointName', 'Value': endpoint_name},
                {'Name': 'Stage', 'Value': 'Inference'}
            ]
            
            metric_data = [
                {
                    'MetricName': 'InferenceLatency',
                    'Value': float(latency_ms),
                    'Unit': 'Milliseconds',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': dimensions
                },
                {
                    'MetricName': 'InferenceSuccess',
                    'Value': 1.0 if success else 0.0,
                    'Unit': 'Count',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': dimensions
                }
            ]
            
            if prediction_value is not None:
                metric_data.append({
                    'MetricName': 'PredictionValue',
                    'Value': float(prediction_value),
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': dimensions
                })
            
            self.cloudwatch.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
        except ClientError as e:
            logger.error(f"Failed to publish inference metrics: {str(e)}")
    
    def publish_model_drift_metrics(
        self,
        model_name: str,
        drift_score: float,
        feature_drifts: Dict[str, float]
    ):
        """
        Publish model drift metrics
        
        Args:
            model_name: Name of the model
            drift_score: Overall drift score (0-1, higher = more drift)
            feature_drifts: Per-feature drift scores
        """
        try:
            dimensions = [
                {'Name': 'ModelName', 'Value': model_name},
                {'Name': 'Stage', 'Value': 'Monitoring'}
            ]
            
            metric_data = [
                {
                    'MetricName': 'ModelDriftScore',
                    'Value': float(drift_score),
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': dimensions
                }
            ]
            
            # Add per-feature drift metrics
            for feature_name, drift_value in feature_drifts.items():
                metric_data.append({
                    'MetricName': 'FeatureDrift',
                    'Value': float(drift_value),
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': dimensions + [
                        {'Name': 'FeatureName', 'Value': feature_name}
                    ]
                })
            
            self.cloudwatch.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
            logger.info(f"Published drift metrics for {model_name}")
            
        except ClientError as e:
            logger.error(f"Failed to publish drift metrics: {str(e)}")
    
    def publish_data_quality_metrics(
        self,
        data_source: str,
        metrics: Dict[str, float]
    ):
        """
        Publish data quality metrics
        
        Args:
            data_source: Name of data source (e.g., 'IMD', 'AGMARKNET')
            metrics: Dict of quality metrics (completeness, freshness, etc.)
        """
        try:
            dimensions = [
                {'Name': 'DataSource', 'Value': data_source},
                {'Name': 'Stage', 'Value': 'DataQuality'}
            ]
            
            metric_data = []
            
            for metric_name, value in metrics.items():
                metric_data.append({
                    'MetricName': metric_name,
                    'Value': float(value),
                    'Unit': 'None',
                    'Timestamp': datetime.utcnow(),
                    'Dimensions': dimensions
                })
            
            self.cloudwatch.put_metric_data(
                Namespace=self.namespace,
                MetricData=metric_data
            )
            
            logger.info(f"Published data quality metrics for {data_source}")
            
        except ClientError as e:
            logger.error(f"Failed to publish data quality metrics: {str(e)}")
    
    def create_dashboard(self, dashboard_name: str, model_names: List[str]):
        """
        Create CloudWatch dashboard for ML models
        
        Args:
            dashboard_name: Name for the dashboard
            model_names: List of model names to include
        """
        try:
            # Dashboard body with widgets for each model
            widgets = []
            
            # Training metrics widget
            for i, model_name in enumerate(model_names):
                widgets.append({
                    "type": "metric",
                    "x": 0,
                    "y": i * 6,
                    "width": 12,
                    "height": 6,
                    "properties": {
                        "metrics": [
                            [self.namespace, "r2", {"stat": "Average", "label": "R² Score"}],
                            [self.namespace, "mape", {"stat": "Average", "label": "MAPE (%)"}],
                            [self.namespace, "rmse", {"stat": "Average", "label": "RMSE"}]
                        ],
                        "view": "timeSeries",
                        "stacked": False,
                        "region": "ap-south-1",
                        "title": f"{model_name} - Training Metrics",
                        "period": 300,
                        "dimensions": {
                            "ModelName": model_name,
                            "Stage": "Training"
                        }
                    }
                })
                
                # Inference metrics widget
                widgets.append({
                    "type": "metric",
                    "x": 12,
                    "y": i * 6,
                    "width": 12,
                    "height": 6,
                    "properties": {
                        "metrics": [
                            [self.namespace, "InferenceLatency", {"stat": "Average", "label": "Avg Latency"}],
                            [self.namespace, "InferenceLatency", {"stat": "p99", "label": "P99 Latency"}],
                            [self.namespace, "InferenceSuccess", {"stat": "Sum", "label": "Success Count"}]
                        ],
                        "view": "timeSeries",
                        "stacked": False,
                        "region": "ap-south-1",
                        "title": f"{model_name} - Inference Metrics",
                        "period": 300,
                        "dimensions": {
                            "EndpointName": f"{model_name}-endpoint",
                            "Stage": "Inference"
                        }
                    }
                })
            
            dashboard_body = json.dumps({"widgets": widgets})
            
            self.cloudwatch.put_dashboard(
                DashboardName=dashboard_name,
                DashboardBody=dashboard_body
            )
            
            logger.info(f"Created CloudWatch dashboard: {dashboard_name}")
            
        except ClientError as e:
            logger.error(f"Failed to create dashboard: {str(e)}")
    
    def create_alarms(
        self,
        endpoint_name: str,
        alarm_email: str,
        latency_threshold_ms: float = 500,
        error_rate_threshold: float = 0.05
    ):
        """
        Create CloudWatch alarms for model endpoint
        
        Args:
            endpoint_name: SageMaker endpoint name
            alarm_email: Email for alarm notifications
            latency_threshold_ms: Latency threshold in milliseconds
            error_rate_threshold: Error rate threshold (0-1)
        """
        try:
            # Create SNS topic for alarms
            sns = boto3.client('sns', region_name='ap-south-1')
            
            topic_name = f"gramsense-ml-alarms-{endpoint_name}"
            topic_response = sns.create_topic(Name=topic_name)
            topic_arn = topic_response['TopicArn']
            
            # Subscribe email to topic
            sns.subscribe(
                TopicArn=topic_arn,
                Protocol='email',
                Endpoint=alarm_email
            )
            
            logger.info(f"Created SNS topic: {topic_arn}")
            logger.info(f"Subscribed {alarm_email} to alarms")
            
            # High latency alarm
            self.cloudwatch.put_metric_alarm(
                AlarmName=f"{endpoint_name}-high-latency",
                ComparisonOperator='GreaterThanThreshold',
                EvaluationPeriods=2,
                MetricName='InferenceLatency',
                Namespace=self.namespace,
                Period=300,
                Statistic='Average',
                Threshold=latency_threshold_ms,
                ActionsEnabled=True,
                AlarmActions=[topic_arn],
                AlarmDescription=f'Alarm when {endpoint_name} latency exceeds {latency_threshold_ms}ms',
                Dimensions=[
                    {'Name': 'EndpointName', 'Value': endpoint_name}
                ]
            )
            
            # High error rate alarm
            self.cloudwatch.put_metric_alarm(
                AlarmName=f"{endpoint_name}-high-error-rate",
                ComparisonOperator='LessThanThreshold',
                EvaluationPeriods=2,
                MetricName='InferenceSuccess',
                Namespace=self.namespace,
                Period=300,
                Statistic='Average',
                Threshold=1.0 - error_rate_threshold,
                ActionsEnabled=True,
                AlarmActions=[topic_arn],
                AlarmDescription=f'Alarm when {endpoint_name} error rate exceeds {error_rate_threshold*100}%',
                Dimensions=[
                    {'Name': 'EndpointName', 'Value': endpoint_name}
                ]
            )
            
            logger.info(f"Created CloudWatch alarms for {endpoint_name}")
            
        except ClientError as e:
            logger.error(f"Failed to create alarms: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description='Publish ML metrics to CloudWatch')
    parser.add_argument('--action', type=str, required=True,
                        choices=['publish-training', 'publish-inference', 'create-dashboard', 'create-alarms'],
                        help='Action to perform')
    parser.add_argument('--model-name', type=str, help='Model name')
    parser.add_argument('--model-version', type=str, default='v1.0', help='Model version')
    parser.add_argument('--endpoint-name', type=str, help='SageMaker endpoint name')
    parser.add_argument('--metrics-file', type=str, help='JSON file with metrics')
    parser.add_argument('--dashboard-name', type=str, help='Dashboard name')
    parser.add_argument('--alarm-email', type=str, help='Email for alarm notifications')
    
    args = parser.parse_args()
    
    publisher = CloudWatchMetricsPublisher()
    
    if args.action == 'publish-training':
        # Load metrics from file
        with open(args.metrics_file, 'r') as f:
            metrics = json.load(f)
        
        publisher.publish_training_metrics(
            model_name=args.model_name,
            model_version=args.model_version,
            metrics=metrics
        )
        print(f"✅ Published training metrics for {args.model_name}")
    
    elif args.action == 'publish-inference':
        # Example inference metrics
        publisher.publish_inference_metrics(
            endpoint_name=args.endpoint_name,
            latency_ms=45.0,
            success=True,
            prediction_value=4.2
        )
        print(f"✅ Published inference metrics for {args.endpoint_name}")
    
    elif args.action == 'create-dashboard':
        models = ['yield-predictor', 'water-predictor', 'income-predictor']
        publisher.create_dashboard(
            dashboard_name=args.dashboard_name,
            model_names=models
        )
        print(f"✅ Created dashboard: {args.dashboard_name}")
    
    elif args.action == 'create-alarms':
        publisher.create_alarms(
            endpoint_name=args.endpoint_name,
            alarm_email=args.alarm_email
        )
        print(f"✅ Created alarms for {args.endpoint_name}")


if __name__ == '__main__':
    logging.basicConfig(level=logging.INFO)
    main()
