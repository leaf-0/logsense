"""
Anomaly Detection ML Models
"""

import logging
import numpy as np
import pandas as pd
from typing import List, Dict, Any, Tuple
from sklearn.ensemble import IsolationForest
from sklearn.svm import OneClassSVM
from sklearn.preprocessing import StandardScaler
import joblib
import os

logger = logging.getLogger(__name__)

class AnomalyDetector:
    """
    Main anomaly detection class with multiple ML models
    """
    
    def __init__(self):
        self.models = {}
        self.scalers = {}
        self.current_model = "isolation_forest"
        self.model_dir = "../data/models"
        os.makedirs(self.model_dir, exist_ok=True)
        
        # Initialize available models
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize available ML models"""
        self.models = {
            "isolation_forest": IsolationForest(
                contamination=0.1,
                random_state=42,
                n_estimators=100
            ),
            "one_class_svm": OneClassSVM(
                kernel="rbf",
                gamma="scale",
                nu=0.1
            )
        }
        
        # Initialize scalers for each model
        for model_name in self.models.keys():
            self.scalers[model_name] = StandardScaler()
    
    def preprocess_data(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Preprocess log data for ML models
        """
        try:
            # Get numeric columns for ML processing
            numeric_columns = data.select_dtypes(include=[np.number]).columns.tolist()

            # Exclude non-feature columns
            exclude_columns = ['id', 'is_anomaly', 'anomaly_score', 'processed_at']
            feature_columns = [col for col in numeric_columns if col not in exclude_columns]

            if not feature_columns:
                raise ValueError("No numeric features found for ML processing")

            # Select only feature columns
            processed_data = data[feature_columns].copy()

            # Handle missing values
            processed_data = processed_data.fillna(processed_data.median())

            # Remove infinite values
            processed_data = processed_data.replace([np.inf, -np.inf], np.nan)
            processed_data = processed_data.fillna(processed_data.median())

            logger.info(f"Preprocessed data: {processed_data.shape[0]} samples, {processed_data.shape[1]} features")
            return processed_data

        except Exception as e:
            logger.error(f"Error preprocessing data: {e}")
            raise
    
    def train(self, data: pd.DataFrame, model_name: str = None) -> Dict[str, Any]:
        """
        Train the specified model or current model
        """
        if model_name is None:
            model_name = self.current_model
        
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not available")
        
        try:
            # Preprocess data
            processed_data = self.preprocess_data(data)
            
            # Scale features
            scaled_data = self.scalers[model_name].fit_transform(processed_data)
            
            # Train model
            self.models[model_name].fit(scaled_data)
            
            # Save model and scaler
            self._save_model(model_name)
            
            logger.info(f"Model {model_name} trained successfully")
            
            return {
                "model": model_name,
                "status": "trained",
                "samples": len(data),
                "features": processed_data.shape[1] if len(processed_data.shape) > 1 else 1
            }
            
        except Exception as e:
            logger.error(f"Error training model {model_name}: {e}")
            raise
    
    def predict(self, data: pd.DataFrame, model_name: str = None) -> List[Dict[str, Any]]:
        """
        Predict anomalies using the specified model
        """
        if model_name is None:
            model_name = self.current_model
        
        if model_name not in self.models:
            raise ValueError(f"Model {model_name} not available")
        
        try:
            # Load model if not already loaded
            self._load_model(model_name)
            
            # Preprocess data
            processed_data = self.preprocess_data(data)
            
            # Scale features
            scaled_data = self.scalers[model_name].transform(processed_data)
            
            # Make predictions
            predictions = self.models[model_name].predict(scaled_data)
            scores = self.models[model_name].score_samples(scaled_data)
            
            # Convert predictions to results
            results = []
            for i, (pred, score) in enumerate(zip(predictions, scores)):
                results.append({
                    "index": i,
                    "is_anomaly": pred == -1,
                    "anomaly_score": float(score),
                    "confidence": self._calculate_confidence(score),
                    "anomaly_type": self._classify_anomaly_type(score, pred)
                })
            
            return results
            
        except Exception as e:
            logger.error(f"Error predicting with model {model_name}: {e}")
            raise
    
    def _calculate_confidence(self, score: float) -> float:
        """Calculate confidence score from anomaly score"""
        # Simple confidence calculation - can be improved
        return min(abs(score) * 10, 1.0)
    
    def _classify_anomaly_type(self, score: float, prediction: int) -> str:
        """Classify the type of anomaly based on score"""
        if prediction == 1:  # Normal
            return "normal"
        
        # Simple classification based on score
        if score < -0.5:
            return "high_severity"
        elif score < -0.2:
            return "medium_severity"
        else:
            return "low_severity"
    
    def _save_model(self, model_name: str):
        """Save trained model and scaler to disk"""
        model_path = os.path.join(self.model_dir, f"{model_name}_model.joblib")
        scaler_path = os.path.join(self.model_dir, f"{model_name}_scaler.joblib")
        
        joblib.dump(self.models[model_name], model_path)
        joblib.dump(self.scalers[model_name], scaler_path)
        
        logger.info(f"Model {model_name} saved to {model_path}")
    
    def _load_model(self, model_name: str):
        """Load trained model and scaler from disk"""
        model_path = os.path.join(self.model_dir, f"{model_name}_model.joblib")
        scaler_path = os.path.join(self.model_dir, f"{model_name}_scaler.joblib")
        
        if os.path.exists(model_path) and os.path.exists(scaler_path):
            self.models[model_name] = joblib.load(model_path)
            self.scalers[model_name] = joblib.load(scaler_path)
            logger.info(f"Model {model_name} loaded from {model_path}")
    
    def get_available_models(self) -> List[str]:
        """Get list of available models"""
        return list(self.models.keys())
    
    def set_current_model(self, model_name: str):
        """Set the current active model"""
        if model_name in self.models:
            self.current_model = model_name
            logger.info(f"Current model set to {model_name}")
        else:
            raise ValueError(f"Model {model_name} not available")

    def auto_select_model(self, data: pd.DataFrame) -> str:
        """
        Automatically select the best model based on data characteristics
        """
        try:
            data_size = len(data)
            feature_count = data.shape[1] if len(data.shape) > 1 else 1

            logger.info(f"Auto-selecting model for {data_size} samples with {feature_count} features")

            # Simple heuristics for model selection
            if data_size < 1000:
                # For small datasets, use Isolation Forest (faster, less prone to overfitting)
                selected_model = "isolation_forest"
                reason = "Small dataset - Isolation Forest is more suitable"
            elif feature_count > 10:
                # For high-dimensional data, use One-Class SVM
                selected_model = "one_class_svm"
                reason = "High-dimensional data - One-Class SVM handles curse of dimensionality better"
            else:
                # Default to Isolation Forest for medium-sized datasets
                selected_model = "isolation_forest"
                reason = "Medium dataset - Isolation Forest provides good balance"

            logger.info(f"Selected model: {selected_model} - {reason}")
            self.set_current_model(selected_model)

            return selected_model

        except Exception as e:
            logger.error(f"Error in auto model selection: {e}")
            # Fallback to default model
            return self.current_model

    def evaluate_model(self, data: pd.DataFrame, model_name: str = None) -> Dict[str, float]:
        """
        Evaluate model performance using various metrics
        """
        if model_name is None:
            model_name = self.current_model

        try:
            # Preprocess data
            processed_data = self.preprocess_data(data)

            # Scale features
            scaled_data = self.scalers[model_name].transform(processed_data)

            # Get predictions and scores
            predictions = self.models[model_name].predict(scaled_data)
            scores = self.models[model_name].score_samples(scaled_data)

            # Calculate metrics
            anomaly_count = np.sum(predictions == -1)
            normal_count = np.sum(predictions == 1)
            anomaly_rate = anomaly_count / len(predictions)

            # Calculate score statistics
            score_mean = np.mean(scores)
            score_std = np.std(scores)
            score_min = np.min(scores)
            score_max = np.max(scores)

            evaluation_results = {
                "total_samples": len(predictions),
                "anomalies_detected": int(anomaly_count),
                "normal_samples": int(normal_count),
                "anomaly_rate": float(anomaly_rate),
                "score_mean": float(score_mean),
                "score_std": float(score_std),
                "score_min": float(score_min),
                "score_max": float(score_max),
                "model_name": model_name
            }

            logger.info(f"Model evaluation completed: {anomaly_count} anomalies in {len(predictions)} samples")
            return evaluation_results

        except Exception as e:
            logger.error(f"Error evaluating model {model_name}: {e}")
            raise

    def batch_predict(self, data: pd.DataFrame, batch_size: int = 1000) -> List[Dict[str, Any]]:
        """
        Process large datasets in batches to manage memory usage
        """
        try:
            total_samples = len(data)
            all_results = []

            logger.info(f"Processing {total_samples} samples in batches of {batch_size}")

            for start_idx in range(0, total_samples, batch_size):
                end_idx = min(start_idx + batch_size, total_samples)
                batch_data = data.iloc[start_idx:end_idx]

                # Process batch
                batch_results = self.predict(batch_data)

                # Adjust indices to match original dataset
                for result in batch_results:
                    result["index"] = start_idx + result["index"]

                all_results.extend(batch_results)

                logger.info(f"Processed batch {start_idx}-{end_idx} ({len(batch_results)} samples)")

            return all_results

        except Exception as e:
            logger.error(f"Error in batch prediction: {e}")
            raise
