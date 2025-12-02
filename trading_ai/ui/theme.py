"""
Shared theme configuration for all UI pages
"""

def apply_theme():
    """Apply white theme styling to Streamlit pages"""
    import streamlit as st
    
    st.markdown("""
        <style>
        /* Force light theme */
        [data-testid="stAppViewContainer"] {
            background-color: #ffffff;
        }
        
        [data-testid="stHeader"] {
            background-color: #ffffff;
        }
        
        [data-testid="stSidebar"] {
            background-color: #f8f9fa;
        }
        
        /* Text colors */
        .stMarkdown, .stText, p, h1, h2, h3, h4, h5, h6, label, span {
            color: #262730 !important;
        }
        
        /* Metrics styling */
        [data-testid="stMetricValue"] {
            color: #0e1117 !important;
        }
        
        [data-testid="stMetricLabel"] {
            color: #31333F !important;
        }
        
        /* Dataframe styling */
        [data-testid="stDataFrame"] {
            background-color: #ffffff;
        }
        
        /* Input fields */
        .stTextInput input, .stNumberInput input, .stSelectbox select {
            background-color: #ffffff;
            color: #262730;
            border: 1px solid #d0d0d0;
        }
        
        /* Buttons */
        .stButton button {
            background-color: #4CAF50;
            color: white;
            border: none;
            border-radius: 4px;
        }
        
        .stButton button:hover {
            background-color: #45a049;
        }
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            background-color: #f8f9fa;
        }
        
        .stTabs [data-baseweb="tab"] {
            color: #262730;
        }
        
        /* Expander */
        .streamlit-expanderHeader {
            background-color: #f8f9fa;
            color: #262730 !important;
        }
        
        /* Success/Info/Warning/Error boxes */
        .stAlert {
            background-color: #ffffff;
            border: 1px solid #d0d0d0;
        }
        
        /* Code blocks */
        .stCodeBlock {
            background-color: #f5f5f5;
        }
        
        /* Plotly charts white background */
        .js-plotly-plot {
            background-color: #ffffff !important;
        }
        </style>
    """, unsafe_allow_html=True)
