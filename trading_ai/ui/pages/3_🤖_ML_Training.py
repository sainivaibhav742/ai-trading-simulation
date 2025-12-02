"""
ML Training Page - Train machine learning models for predictions
"""
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import plotly.express as px
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent.parent))

from trading_ai.core.features import create_feature_matrix, load_feature_matrix, get_feature_list
from trading_ai.core.ml_model import MLModel
from trading_ai.utils.config import SYMBOLS
from trading_ai.utils.logger import get_logger

logger = get_logger(__name__)

st.set_page_config(page_title="ML Training", page_icon="🤖", layout="wide")

# Apply white theme
sys.path.append(str(Path(__file__).parent.parent))
from theme import apply_theme
apply_theme()

st.title("🤖 Machine Learning Training")
st.markdown("### Train ML models for price prediction")
st.markdown("---")

# Sidebar configuration
st.sidebar.header("⚙️ ML Configuration")

# Symbol selection
symbol = st.sidebar.selectbox("Select Symbol", options=SYMBOLS, index=0)

st.sidebar.markdown("---")
st.sidebar.markdown("### Model Settings")

# Model type
model_type = st.sidebar.selectbox(
    "Model Type",
    options=['lightgbm', 'xgboost'],
    index=0
)

# Label configuration
st.sidebar.markdown("### Label Configuration")

look_ahead = st.sidebar.slider("Look Ahead Period (days)", 1, 20, 5)
threshold = st.sidebar.slider("Classification Threshold (%)", 0.5, 5.0, 1.0, 0.5) / 100

# Train/test split
train_split = st.sidebar.slider("Train/Test Split (%)", 50, 90, 80) / 100

st.sidebar.markdown("---")

# Generate features button
generate_features_btn = st.sidebar.button("🔬 Generate Features", use_container_width=True)

if generate_features_btn:
    with st.spinner(f"Generating features for {symbol}..."):
        try:
            from trading_ai.core.ingestion import load_data
            
            df = load_data(symbol, data_type='raw')
            if df is None:
                st.error(f"❌ No data found for {symbol}. Please fetch data first.")
            else:
                df_features = create_feature_matrix(symbol)
                if df_features is not None:
                    st.session_state['features_df'] = df_features
                    st.session_state['features_symbol'] = symbol
                    st.success(f"✅ Generated {len(df_features.columns)} features")
                else:
                    st.error("❌ Failed to generate features")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")
            logger.error(f"Feature generation error: {e}", exc_info=True)

# Load existing features button
load_features_btn = st.sidebar.button("📂 Load Saved Features", use_container_width=True)

if load_features_btn:
    df_features = load_feature_matrix(symbol)
    if df_features is not None:
        st.session_state['features_df'] = df_features
        st.session_state['features_symbol'] = symbol
        st.success(f"✅ Loaded features: {len(df_features)} rows, {len(df_features.columns)} features")
    else:
        st.warning(f"⚠️ No saved features found for {symbol}")

# Feature selection
if 'features_df' in st.session_state:
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Feature Selection")
    
    df_features = st.session_state['features_df']
    
    # Get available feature categories
    categories = ['momentum', 'trend', 'volatility', 'volume', 'basic']
    
    selected_categories = st.sidebar.multiselect(
        "Feature Categories",
        options=categories,
        default=categories
    )
    
    # Get features from selected categories
    selected_features = []
    for cat in selected_categories:
        selected_features.extend(get_feature_list(cat))
    
    # Filter to available features
    available_features = [f for f in selected_features if f in df_features.columns]
    
    st.sidebar.info(f"📊 {len(available_features)} features selected")

# Train model button
train_btn = st.sidebar.button("🚀 Train Model", use_container_width=True)

# Main content
if train_btn and 'features_df' in st.session_state:
    with st.spinner(f"Training {model_type} model for {symbol}..."):
        try:
            df_features = st.session_state['features_df']
            
            # Initialize model
            ml_model = MLModel(model_type=model_type)
            
            # Create labels
            labels = ml_model.create_labels(
                df_features,
                method='classification',
                look_ahead=look_ahead,
                threshold=threshold
            )
            
            # Add labels to dataframe
            df_features['label'] = labels
            
            # Prepare data
            X_train, X_test, y_train, y_test = ml_model.prepare_data(
                df_features,
                feature_cols=available_features,
                label_col='label',
                train_size=train_split
            )
            
            # Train model
            train_info = ml_model.train(X_train, y_train)
            
            # Evaluate model
            metrics = ml_model.evaluate(X_test, y_test)
            
            # Get feature importance
            feature_importance = ml_model.get_feature_importance(top_n=20)
            
            # Make predictions
            y_pred = ml_model.predict(X_test)
            y_proba = ml_model.predict_proba(X_test)
            
            # Store in session state
            st.session_state['ml_model'] = ml_model
            st.session_state['ml_metrics'] = metrics
            st.session_state['ml_feature_importance'] = feature_importance
            st.session_state['ml_predictions'] = {
                'y_test': y_test,
                'y_pred': y_pred,
                'y_proba': y_proba,
                'X_test': X_test
            }
            st.session_state['ml_symbol'] = symbol
            
            st.success("✅ Model trained successfully!")
            
        except Exception as e:
            st.error(f"❌ Training error: {str(e)}")
            logger.error(f"ML training error: {e}", exc_info=True)

# Display results
if 'ml_metrics' in st.session_state:
    metrics = st.session_state['ml_metrics']
    symbol = st.session_state.get('ml_symbol', 'Unknown')
    
    st.markdown("## 📊 Model Performance")
    st.markdown(f"**Symbol**: {symbol} | **Model**: {model_type.upper()}")
    st.markdown("---")
    
    # Key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("Accuracy", f"{metrics['accuracy']*100:.2f}%")
    with col2:
        st.metric("Precision", f"{metrics['precision']*100:.2f}%")
    with col3:
        st.metric("Recall", f"{metrics['recall']*100:.2f}%")
    with col4:
        st.metric("F1 Score", f"{metrics['f1_score']*100:.2f}%")
    
    st.markdown("---")
    
    # Tabs for different analyses
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Confusion Matrix",
        "📈 Feature Importance",
        "🎯 Predictions",
        "📋 Classification Report"
    ])
    
    with tab1:
        st.markdown("### Confusion Matrix")
        
        cm = np.array(metrics['confusion_matrix'])
        
        # Create heatmap
        fig = go.Figure(data=go.Heatmap(
            z=cm,
            x=['Sell', 'Hold', 'Buy'],
            y=['Sell', 'Hold', 'Buy'],
            text=cm,
            texttemplate='%{text}',
            textfont={"size": 16},
            colorscale='Blues'
        ))
        
        fig.update_layout(
            title="Confusion Matrix",
            xaxis_title="Predicted",
            yaxis_title="Actual",
            height=500
        )
        
        st.plotly_chart(fig, use_container_width=True)
        
        # Calculate per-class accuracy
        col1, col2, col3 = st.columns(3)
        
        with col1:
            sell_acc = cm[0, 0] / cm[0].sum() if cm[0].sum() > 0 else 0
            st.metric("Sell Accuracy", f"{sell_acc*100:.1f}%")
        
        with col2:
            hold_acc = cm[1, 1] / cm[1].sum() if cm[1].sum() > 0 else 0
            st.metric("Hold Accuracy", f"{hold_acc*100:.1f}%")
        
        with col3:
            buy_acc = cm[2, 2] / cm[2].sum() if cm[2].sum() > 0 else 0
            st.metric("Buy Accuracy", f"{buy_acc*100:.1f}%")
    
    with tab2:
        st.markdown("### Top 20 Most Important Features")
        
        feature_importance = st.session_state.get('ml_feature_importance')
        
        if feature_importance is not None:
            fig = px.bar(
                feature_importance,
                x='importance',
                y='feature',
                orientation='h',
                title='Feature Importance',
                labels={'importance': 'Importance', 'feature': 'Feature'}
            )
            
            fig.update_layout(height=600, yaxis={'categoryorder': 'total ascending'})
            st.plotly_chart(fig, use_container_width=True)
            
            # Display table
            st.dataframe(feature_importance, use_container_width=True, hide_index=True)
    
    with tab3:
        st.markdown("### Model Predictions")
        
        predictions = st.session_state.get('ml_predictions')
        
        if predictions is not None:
            # Create prediction distribution
            pred_counts = pd.Series(predictions['y_pred']).value_counts().sort_index()
            pred_labels = {-1: 'Sell', 0: 'Hold', 1: 'Buy'}
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Prediction distribution
                fig = go.Figure(data=[
                    go.Bar(
                        x=[pred_labels.get(i, str(i)) for i in pred_counts.index],
                        y=pred_counts.values,
                        text=pred_counts.values,
                        textposition='auto',
                        marker_color=['red', 'gray', 'green']
                    )
                ])
                
                fig.update_layout(
                    title="Prediction Distribution",
                    xaxis_title="Signal",
                    yaxis_title="Count",
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                # Confidence distribution
                max_proba = predictions['y_proba'].max(axis=1)
                
                fig = go.Figure(data=[
                    go.Histogram(x=max_proba, nbinsx=50, marker_color='#636EFA')
                ])
                
                fig.update_layout(
                    title="Prediction Confidence Distribution",
                    xaxis_title="Max Probability",
                    yaxis_title="Frequency",
                    height=400
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            # Sample predictions
            st.markdown("#### Sample Predictions (Last 20)")
            
            sample_df = pd.DataFrame({
                'Actual': predictions['y_test'].tail(20).map(pred_labels),
                'Predicted': pd.Series(predictions['y_pred'][-20:]).map(pred_labels),
                'Confidence': max_proba[-20:],
                'Correct': predictions['y_test'].tail(20).values == predictions['y_pred'][-20:]
            })
            
            st.dataframe(
                sample_df.style.apply(
                    lambda x: ['background-color: lightgreen' if v else 'background-color: lightcoral' 
                              for v in x], 
                    subset=['Correct']
                ),
                use_container_width=True,
                hide_index=True
            )
    
    with tab4:
        st.markdown("### Detailed Classification Report")
        
        report = metrics['classification_report']
        
        # Convert to DataFrame
        report_df = pd.DataFrame(report).transpose()
        
        # Format and display
        st.dataframe(
            report_df.style.format({
                'precision': '{:.3f}',
                'recall': '{:.3f}',
                'f1-score': '{:.3f}',
                'support': '{:.0f}'
            }),
            use_container_width=True
        )
    
    st.markdown("---")
    
    # Save model section
    st.markdown("### 💾 Save Model")
    
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.info("💡 Save this trained model for later use in live trading or backtesting")
    
    with col2:
        if st.button("💾 Save Model", use_container_width=True):
            ml_model = st.session_state.get('ml_model')
            if ml_model is not None:
                success = ml_model.save(symbol)
                if success:
                    st.success("✅ Model saved!")
                else:
                    st.error("❌ Failed to save model")

else:
    # Instructions
    st.info("👈 Generate or load features, then configure and train your model")
    
    st.markdown("""
    ### 📖 How to Use:
    
    1. **Select Symbol**: Choose a symbol with downloaded data
    2. **Generate Features**: Create technical indicators and features
    3. **Configure Model**: Set model type and parameters
    4. **Configure Labels**: Set prediction horizon and threshold
    5. **Select Features**: Choose feature categories to include
    6. **Train Model**: Click to start training
    7. **Analyze Results**: Review metrics and predictions
    8. **Save Model**: Save for later use
    
    ### 🎯 Model Types:
    
    - **LightGBM**: Fast gradient boosting, good for large datasets
    - **XGBoost**: Powerful gradient boosting, highly accurate
    
    ### 📊 Understanding Metrics:
    
    - **Accuracy**: Overall correctness of predictions
    - **Precision**: Of predicted positives, how many were correct
    - **Recall**: Of actual positives, how many were found
    - **F1 Score**: Harmonic mean of precision and recall
    
    ### 💡 Tips:
    
    - Use **longer look-ahead** periods for trend following
    - Use **shorter look-ahead** periods for momentum trading
    - Higher **threshold** = fewer but stronger signals
    - **Feature importance** shows which indicators matter most
    - Aim for **>55% accuracy** for profitable trading
    - Watch for **overfitting** - validate on unseen data
    """)

st.markdown("---")
st.markdown("*Machine learning predictions are not guarantees of future performance*")
