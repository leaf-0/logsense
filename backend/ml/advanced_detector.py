"""
Advanced Anomaly Detection with Deep Learning Models
"""

import numpy as np
import pandas as pd
import logging
from typing import Dict, List, Any, Tuple
from sklearn.preprocessing import MinMaxScaler
from sklearn.model_selection import train_test_split
import joblib
import os

logger = logging.getLogger(__name__)

try:
    # Try to import TensorFlow for deep learning models
    import tensorflow as tf
    from tensorflow.keras.models import Model, Sequential
    from tensorflow.keras.layers import Dense, Input, Dropout
    from tensorflow.keras.optimizers import Adam
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    logger.warning("TensorFlow not available. Deep learning models will be disabled.")

class AutoEncoder:
    """
    Autoencoder-based anomaly detection
    """
    
    def __init__(self, encoding_dim: int = 32):
        self.encoding_dim = encoding_dim
        self.model = None
        self.scaler = MinMaxScaler()
        self.threshold = None
        self.trained = False
    
    def build_model(self, input_dim: int):
        """Build autoencoder model"""
        if not TENSORFLOW_AVAILABLE:
            raise ImportError("TensorFlow is required for autoencoder models")
        
        # Input layer
        input_layer = Input(shape=(input_dim,))
        
        # Encoder
        encoded = Dense(self.encoding_dim * 2, activation='relu')(input_layer)
        encoded = Dropout(0.2)(encoded)
        encoded = Dense(self.encoding_dim, activation='relu')(encoded)
        
        # Decoder
        decoded = Dense(self.encoding_dim * 2, activation='relu')(encoded)
        decoded = Dropout(0.2)(decoded)
        decoded = Dense(input_dim, activation='sigmoid')(decoded)
        
        # Create model
        self.model = Model(input_layer, decoded)
        self.model.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
        
        logger.info(f"Built autoencoder model with input_dim={input_dim}, encoding_dim={self.encoding_dim}")
    
    def train(self, data: np.ndarray, validation_split: float = 0.2, epochs: int = 100):
        """Train the autoencoder"""
        if not TENSORFLOW_AVAILABLE:
            raise ImportError("TensorFlow is required for autoencoder models")
        
        # Scale data
        scaled_data = self.scaler.fit_transform(data)
        
        # Build model if not already built
        if self.model is None:
            self.build_model(data.shape[1])
        
        # Train model
        history = self.model.fit(
            scaled_data, scaled_data,
            epochs=epochs,
            batch_size=32,
            validation_split=validation_split,
            shuffle=True,
            verbose=0
        )
        
        # Calculate reconstruction threshold
        reconstructions = self.model.predict(scaled_data, verbose=0)
        mse = np.mean(np.power(scaled_data - reconstructions, 2), axis=1)
        self.threshold = np.percentile(mse, 95)  # 95th percentile as threshold
        
        self.trained = True
        logger.info(f"Autoencoder training completed. Threshold: {self.threshold:.6f}")
        
        return history
    
    def predict(self, data: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Predict anomalies using reconstruction error"""
        if not self.trained:
            raise ValueError("Model must be trained before prediction")
        
        # Scale data
        scaled_data = self.scaler.transform(data)
        
        # Get reconstructions
        reconstructions = self.model.predict(scaled_data, verbose=0)
        
        # Calculate reconstruction errors
        mse = np.mean(np.power(scaled_data - reconstructions, 2), axis=1)
        
        # Classify as anomaly if error > threshold
        predictions = (mse > self.threshold).astype(int)
        
        return predictions, mse

class AdvancedAnomalyDetector:
    """
    Advanced anomaly detector with multiple algorithms and automatic selection
    """
    
    def __init__(self):
        self.models = {}
        self.model_performance = {}
        self.current_model = None
        self.model_dir = "../data/models"
        os.makedirs(self.model_dir, exist_ok=True)
        
        # Initialize models
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize available models"""
        from sklearn.ensemble import IsolationForest
        from sklearn.svm import OneClassSVM
        from sklearn.neighbors import LocalOutlierFactor
        
        self.models = {
            "isolation_forest": {
                "model": IsolationForest(contamination=0.1, random_state=42),
                "scaler": MinMaxScaler(),
                "type": "unsupervised"
            },
            "one_class_svm": {
                "model": OneClassSVM(kernel="rbf", gamma="scale", nu=0.1),
                "scaler": MinMaxScaler(),
                "type": "unsupervised"
            },
            "local_outlier_factor": {
                "model": LocalOutlierFactor(n_neighbors=20, contamination=0.1),
                "scaler": MinMaxScaler(),
                "type": "unsupervised"
            }
        }
        
        # Add autoencoder if TensorFlow is available
        if TENSORFLOW_AVAILABLE:
            self.models["autoencoder"] = {
                "model": AutoEncoder(),
                "scaler": MinMaxScaler(),
                "type": "deep_learning"
            }
    
    def intelligent_model_selection(self, data: pd.DataFrame) -> str:
        """
        Intelligently select the best model based on data characteristics
        """
        try:
            n_samples, n_features = data.shape
            
            # Data characteristics analysis
            sparsity = (data == 0).sum().sum() / (n_samples * n_features)
            variance_ratio = data.var().max() / data.var().min() if data.var().min() > 0 else float('inf')
            
            logger.info(f"Data analysis: {n_samples} samples, {n_features} features, "
                       f"sparsity: {sparsity:.3f}, variance_ratio: {variance_ratio:.3f}")
            
            # Model selection logic
            if n_samples < 500:
                selected_model = "isolation_forest"
                reason = "Small dataset - Isolation Forest is efficient and robust"
            elif n_features > 20 and TENSORFLOW_AVAILABLE:
                selected_model = "autoencoder"
                reason = "High-dimensional data - Autoencoder can capture complex patterns"
            elif sparsity > 0.5:
                selected_model = "one_class_svm"
                reason = "Sparse data - One-Class SVM handles sparsity well"
            elif variance_ratio > 100:
                selected_model = "local_outlier_factor"
                reason = "High variance in features - LOF adapts to local density"
            else:
                selected_model = "isolation_forest"
                reason = "General case - Isolation Forest provides good balance"
            
            logger.info(f"Selected model: {selected_model} - {reason}")
            self.current_model = selected_model
            
            return selected_model
            
        except Exception as e:
            logger.error(f"Error in intelligent model selection: {e}")
            return "isolation_forest"  # Fallback
    
    def train_and_evaluate(self, data: pd.DataFrame, test_size: float = 0.2) -> Dict[str, Any]:
        """
        Train the selected model and evaluate its performance
        """
        if self.current_model is None:
            self.current_model = self.intelligent_model_selection(data)
        
        try:
            # Prepare data
            feature_data = data.select_dtypes(include=[np.number])
            feature_data = feature_data.fillna(feature_data.median())
            
            # Split data for evaluation
            train_data, test_data = train_test_split(
                feature_data, test_size=test_size, random_state=42
            )
            
            model_info = self.models[self.current_model]
            model = model_info["model"]
            scaler = model_info["scaler"]
            
            # Scale training data
            train_scaled = scaler.fit_transform(train_data)
            test_scaled = scaler.transform(test_data)
            
            # Train model
            if self.current_model == "autoencoder":
                model.train(train_scaled)
                train_pred, train_scores = model.predict(train_scaled)
                test_pred, test_scores = model.predict(test_scaled)
            elif self.current_model == "local_outlier_factor":
                # LOF doesn't have separate fit/predict
                train_pred = model.fit_predict(train_scaled)
                test_pred = model.fit_predict(test_scaled)
                train_scores = model.negative_outlier_factor_
                test_scores = model.negative_outlier_factor_
            else:
                model.fit(train_scaled)
                train_pred = model.predict(train_scaled)
                test_pred = model.predict(test_scaled)
                train_scores = model.score_samples(train_scaled)
                test_scores = model.score_samples(test_scaled)
            
            # Calculate performance metrics
            train_anomalies = np.sum(train_pred == -1) if self.current_model != "autoencoder" else np.sum(train_pred == 1)
            test_anomalies = np.sum(test_pred == -1) if self.current_model != "autoencoder" else np.sum(test_pred == 1)
            
            results = {
                "model": self.current_model,
                "train_samples": len(train_data),
                "test_samples": len(test_data),
                "train_anomalies": int(train_anomalies),
                "test_anomalies": int(test_anomalies),
                "train_anomaly_rate": float(train_anomalies / len(train_data)),
                "test_anomaly_rate": float(test_anomalies / len(test_data)),
                "train_score_mean": float(np.mean(train_scores)),
                "test_score_mean": float(np.mean(test_scores))
            }
            
            # Store performance for future reference
            self.model_performance[self.current_model] = results
            
            logger.info(f"Training completed for {self.current_model}: "
                       f"{test_anomalies} anomalies in {len(test_data)} test samples")
            
            return results
            
        except Exception as e:
            logger.error(f"Error training model {self.current_model}: {e}")
            raise
