"""
Machine Learning Model Training and Prediction
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import joblib
from datetime import datetime

from sklearn.model_selection import TimeSeriesSplit, cross_val_score
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, confusion_matrix, classification_report
)
import lightgbm as lgb
import xgboost as xgb

from trading_ai.utils.config import MODELS_PATH, ML_TRAIN_TEST_SPLIT, ML_CV_FOLDS
from trading_ai.utils.logger import get_logger
from trading_ai.utils.helpers import save_pickle, load_pickle, save_json, load_json
from trading_ai.core.features import load_feature_matrix

logger = get_logger(__name__)


class MLModel:
    """Machine Learning Model for Trading Predictions"""
    
    def __init__(self, model_type: str = 'lightgbm'):
        """
        Initialize ML model
        
        Args:
            model_type: Type of model ('lightgbm', 'xgboost')
        """
        self.model_type = model_type
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.trained = False
        
        logger.info(f"MLModel initialized: {model_type}")
    
    def create_labels(
        self,
        df: pd.DataFrame,
        method: str = 'classification',
        look_ahead: int = 5,
        threshold: float = 0.01
    ) -> pd.Series:
        """
        Create labels for ML training
        
        Args:
            df: DataFrame with price data
            method: 'classification' or 'regression'
            look_ahead: Periods to look ahead
            threshold: Price change threshold for classification
        
        Returns:
            Series with labels
        """
        if method == 'classification':
            # Calculate future returns
            future_returns = df['close'].pct_change(look_ahead).shift(-look_ahead)
            
            # Create labels: 1 (buy), 0 (hold), -1 (sell)
            labels = pd.Series(0, index=df.index)
            labels[future_returns > threshold] = 1
            labels[future_returns < -threshold] = -1
            
            logger.info(f"Created classification labels: {(labels==1).sum()} buys, "
                       f"{(labels==-1).sum()} sells, {(labels==0).sum()} holds")
            
        elif method == 'regression':
            # Future return as continuous label
            labels = df['close'].pct_change(look_ahead).shift(-look_ahead)
            logger.info("Created regression labels")
        
        else:
            raise ValueError(f"Unknown method: {method}")
        
        return labels
    
    def prepare_data(
        self,
        df: pd.DataFrame,
        feature_cols: List[str],
        label_col: str,
        train_size: float = ML_TRAIN_TEST_SPLIT
    ) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
        """
        Prepare data for training
        
        Args:
            df: DataFrame with features and labels
            feature_cols: List of feature column names
            label_col: Label column name
            train_size: Fraction for training set
        
        Returns:
            X_train, X_test, y_train, y_test
        """
        # Remove rows with NaN
        df_clean = df[feature_cols + [label_col]].dropna()
        
        logger.info(f"Data shape after cleaning: {df_clean.shape}")
        
        # Time-based split (NO shuffling!)
        split_idx = int(len(df_clean) * train_size)
        
        train_df = df_clean.iloc[:split_idx]
        test_df = df_clean.iloc[split_idx:]
        
        X_train = train_df[feature_cols]
        y_train = train_df[label_col]
        X_test = test_df[feature_cols]
        y_test = test_df[label_col]
        
        logger.info(f"Train set: {len(X_train)} samples")
        logger.info(f"Test set: {len(X_test)} samples")
        
        # Scale features
        self.scaler = StandardScaler()
        X_train_scaled = pd.DataFrame(
            self.scaler.fit_transform(X_train),
            columns=X_train.columns,
            index=X_train.index
        )
        X_test_scaled = pd.DataFrame(
            self.scaler.transform(X_test),
            columns=X_test.columns,
            index=X_test.index
        )
        
        self.feature_names = feature_cols
        
        return X_train_scaled, X_test_scaled, y_train, y_test
    
    def train(
        self,
        X_train: pd.DataFrame,
        y_train: pd.Series,
        params: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Train the model
        
        Args:
            X_train: Training features
            y_train: Training labels
            params: Model parameters
        
        Returns:
            Training history/info
        """
        logger.info(f"Training {self.model_type} model...")
        
        # Default parameters
        if params is None:
            if self.model_type == 'lightgbm':
                params = {
                    'objective': 'multiclass',
                    'num_class': 3,
                    'metric': 'multi_logloss',
                    'boosting_type': 'gbdt',
                    'num_leaves': 31,
                    'learning_rate': 0.05,
                    'feature_fraction': 0.9,
                    'bagging_fraction': 0.8,
                    'bagging_freq': 5,
                    'verbose': -1
                }
            elif self.model_type == 'xgboost':
                params = {
                    'objective': 'multi:softmax',
                    'num_class': 3,
                    'max_depth': 6,
                    'learning_rate': 0.05,
                    'n_estimators': 100,
                    'verbosity': 0
                }
        
        # Adjust labels for classification (0, 1, 2 instead of -1, 0, 1)
        y_train_adjusted = y_train + 1
        
        # Train model
        if self.model_type == 'lightgbm':
            train_data = lgb.Dataset(X_train, label=y_train_adjusted)
            self.model = lgb.train(
                params,
                train_data,
                num_boost_round=100,
                valid_sets=[train_data],
                callbacks=[lgb.early_stopping(stopping_rounds=10), lgb.log_evaluation(period=0)]
            )
            
        elif self.model_type == 'xgboost':
            self.model = xgb.XGBClassifier(**params)
            self.model.fit(X_train, y_train_adjusted)
        
        self.trained = True
        logger.info("Model training completed")
        
        return {'status': 'success', 'params': params}
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """
        Make predictions
        
        Args:
            X: Features to predict
        
        Returns:
            Predictions array
        """
        if not self.trained or self.model is None:
            raise ValueError("Model not trained yet")
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # Predict
        if self.model_type == 'lightgbm':
            predictions = self.model.predict(X_scaled)
            predictions = np.argmax(predictions, axis=1)
        elif self.model_type == 'xgboost':
            predictions = self.model.predict(X_scaled)
        
        # Adjust back to -1, 0, 1
        predictions = predictions - 1
        
        return predictions
    
    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        """
        Predict probabilities
        
        Args:
            X: Features to predict
        
        Returns:
            Probability array
        """
        if not self.trained or self.model is None:
            raise ValueError("Model not trained yet")
        
        X_scaled = self.scaler.transform(X)
        
        if self.model_type == 'lightgbm':
            probas = self.model.predict(X_scaled)
        elif self.model_type == 'xgboost':
            probas = self.model.predict_proba(X_scaled)
        
        return probas
    
    def evaluate(
        self,
        X_test: pd.DataFrame,
        y_test: pd.Series
    ) -> Dict[str, Any]:
        """
        Evaluate model performance
        
        Args:
            X_test: Test features
            y_test: Test labels
        
        Returns:
            Dictionary of metrics
        """
        logger.info("Evaluating model...")
        
        # Make predictions
        y_pred = self.predict(X_test)
        y_test_adjusted = y_test + 1
        y_pred_adjusted = y_pred + 1
        
        # Calculate metrics
        metrics = {
            'accuracy': accuracy_score(y_test_adjusted, y_pred_adjusted),
            'precision': precision_score(y_test_adjusted, y_pred_adjusted, average='weighted', zero_division=0),
            'recall': recall_score(y_test_adjusted, y_pred_adjusted, average='weighted', zero_division=0),
            'f1_score': f1_score(y_test_adjusted, y_pred_adjusted, average='weighted', zero_division=0)
        }
        
        # Confusion matrix
        cm = confusion_matrix(y_test_adjusted, y_pred_adjusted)
        
        # Classification report
        report = classification_report(
            y_test_adjusted,
            y_pred_adjusted,
            target_names=['Sell', 'Hold', 'Buy'],
            output_dict=True,
            zero_division=0
        )
        
        metrics['confusion_matrix'] = cm.tolist()
        metrics['classification_report'] = report
        
        logger.info(f"Accuracy: {metrics['accuracy']:.4f}")
        logger.info(f"F1 Score: {metrics['f1_score']:.4f}")
        
        return metrics
    
    def get_feature_importance(self, top_n: int = 20) -> pd.DataFrame:
        """
        Get feature importance
        
        Args:
            top_n: Number of top features to return
        
        Returns:
            DataFrame with feature importance
        """
        if not self.trained or self.model is None:
            raise ValueError("Model not trained yet")
        
        if self.model_type == 'lightgbm':
            importance = self.model.feature_importance(importance_type='gain')
            feature_names = self.model.feature_name()
        elif self.model_type == 'xgboost':
            importance = self.model.feature_importances_
            feature_names = self.feature_names
        
        importance_df = pd.DataFrame({
            'feature': feature_names,
            'importance': importance
        }).sort_values('importance', ascending=False)
        
        return importance_df.head(top_n)
    
    def save(self, symbol: str) -> bool:
        """
        Save model to disk
        
        Args:
            symbol: Trading symbol
        
        Returns:
            Success status
        """
        if not self.trained:
            logger.warning("Cannot save untrained model")
            return False
        
        try:
            # Create filename
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            model_file = MODELS_PATH / f"{symbol}_{self.model_type}_{timestamp}.pkl"
            
            # Save model and scaler
            model_data = {
                'model': self.model,
                'scaler': self.scaler,
                'feature_names': self.feature_names,
                'model_type': self.model_type
            }
            
            success = save_pickle(model_data, model_file)
            
            if success:
                logger.info(f"Model saved: {model_file}")
            
            return success
            
        except Exception as e:
            logger.error(f"Failed to save model: {e}")
            return False
    
    def load(self, filepath: Path) -> bool:
        """
        Load model from disk
        
        Args:
            filepath: Path to model file
        
        Returns:
            Success status
        """
        try:
            model_data = load_pickle(filepath)
            
            if model_data is None:
                return False
            
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            self.feature_names = model_data['feature_names']
            self.model_type = model_data['model_type']
            self.trained = True
            
            logger.info(f"Model loaded: {filepath}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False


if __name__ == "__main__":
    print("✓ ML Model module loaded")
