import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import warnings
from pathlib import Path
import logging

warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Set page config
st.set_page_config(page_title="Stock Price Analysis", layout="wide")
st.title("📈 S&P 500 Stock Price Analysis")

# Sidebar for navigation
st.sidebar.header("Navigation")
page = st.sidebar.radio("Select Analysis", [
    "Overview",
    "Stock Prices",
    "Moving Averages",
    "Daily Returns",
    "Correlation Analysis",
    "Detailed Comparison"
])

# ============ DEPLOYMENT-SAFE DATA LOADING ============

def get_data_dir():
    """Get data directory path (cross-platform compatible)"""
    current_path = Path(__file__).parent if Path(__file__).parent != Path('.') else Path('.')
    data_dir = current_path / 'individual_stocks_5yr'
    
    # Fallback to current working directory
    if not data_dir.exists():
        data_dir = Path('.') / 'individual_stocks_5yr'
    
    logger.info(f"Data directory: {data_dir}")
    return data_dir

# Load data
@st.cache_data
def load_data():
    data_dir = get_data_dir()
    company_files = ['AAPL_data.csv', 'AMZN_data.csv', 'GOOG_data.csv', 'MSFT_data.csv']
    
    if not data_dir.exists():
        st.error(f"❌ Data directory not found: {data_dir}")
        return pd.DataFrame()
    
    company_list = [data_dir / f for f in company_files if (data_dir / f).exists()]
    
    if not company_list:
        st.error("❌ No company data files found")
        return pd.DataFrame()
    
    all_data = pd.DataFrame()
    
    for file in company_list:
        try:
            current_df = pd.read_csv(file)
            all_data = pd.concat([all_data, current_df], ignore_index=True)
        except Exception as e:
            st.warning(f"⚠️ Error loading {file.name}: {e}")
            continue
    
    # Data preprocessing
    if not all_data.empty:
        all_data['date'] = pd.to_datetime(all_data['date'], errors='coerce')
    
    return all_data

# Load individual stocks
@st.cache_data
def load_individual_stocks():
    data_dir = get_data_dir()
    stocks = {}
    
    if not data_dir.exists():
        st.error(f"❌ Data directory not found: {data_dir}")
        return stocks
    
    for ticker in ['AAPL', 'AMZN', 'GOOG', 'MSFT']:
        file_path = data_dir / f'{ticker}_data.csv'
        if file_path.exists():
            try:
                df = pd.read_csv(file_path)
                df['date'] = pd.to_datetime(df['date'], errors='coerce')
                stocks[ticker] = df.sort_values('date')
            except Exception as e:
                st.warning(f"⚠️ Error loading {ticker}: {e}")
                continue
    
    return stocks

# Load data
all_data = load_data()
stocks = load_individual_stocks()

# ============ PAGE: Overview ============
if page == "Overview":
    st.header("📊 Data Overview")
    
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Records", len(all_data))
    with col2:
        st.metric("Date Range", f"{all_data['date'].min().date()} to {all_data['date'].max().date()}")
    with col3:
        st.metric("Companies", len(all_data['Name'].unique()))
    with col4:
        st.metric("Unique Dates", all_data['date'].nunique())
    
    st.subheader("Dataset Sample")
    st.dataframe(all_data.head(10), use_container_width=True)
    
    st.subheader("Data Quality")
    col1, col2 = st.columns(2)
    with col1:
        st.write("**Missing Values:**")
        st.dataframe(all_data.isnull().sum())
    with col2:
        st.write("**Data Types:**")
        st.dataframe(all_data.dtypes)

# ============ PAGE: Stock Prices ============
elif page == "Stock Prices":
    st.header("💹 Stock Price Trends")
    
    selected_stocks = st.multiselect("Select Stocks", list(stocks.keys()), default=list(stocks.keys()))
    
    if selected_stocks:
        # Create matplotlib figure
        fig, ax = plt.subplots(figsize=(12, 6))
        
        colors = {'AAPL': '#555555', 'AMZN': '#FF9900', 'GOOG': '#4285F4', 'MSFT': '#00A4EF'}
        
        for stock in selected_stocks:
            df = stocks[stock]
            ax.plot(df['date'], df['close'], label=stock, linewidth=2, color=colors.get(stock, '#000000'))
        
        ax.set_xlabel("Date")
        ax.set_ylabel("Price (USD)")
        ax.set_title("Stock Closing Prices Over Time")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        st.pyplot(fig)
        
        # Stats table
        st.subheader("Stock Statistics")
        stats_data = []
        for stock in selected_stocks:
            df = stocks[stock]
            stats_data.append({
                'Stock': stock,
                'Current Price': f"${df['close'].iloc[-1]:.2f}",
                'Min Price': f"${df['close'].min():.2f}",
                'Max Price': f"${df['close'].max():.2f}",
                'Avg Price': f"${df['close'].mean():.2f}",
                'Price Change': f"{((df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0] * 100):.2f}%"
            })
        
        st.dataframe(pd.DataFrame(stats_data), use_container_width=True)

# ============ PAGE: Moving Averages ============
elif page == "Moving Averages":
    st.header("📈 Moving Averages Analysis")
    
    selected_stock = st.selectbox("Select Stock", list(stocks.keys()))
    ma_periods = st.multiselect("Select MA Periods (days)", [10, 20, 50], default=[10, 20, 50])
    
    if selected_stock and ma_periods:
        df = stocks[selected_stock].copy()
        
        # Calculate moving averages
        for period in ma_periods:
            df[f'MA_{period}'] = df['close'].rolling(window=period).mean()
        
        # Plot
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(df['date'], df['close'], label='Close Price', color='blue', linewidth=1)
        
        colors = {10: 'red', 20: 'orange', 50: 'green'}
        for period in ma_periods:
            ax.plot(df['date'], df[f'MA_{period}'], label=f'MA {period}', 
                   color=colors.get(period, 'gray'), linewidth=2, linestyle='--')
        
        ax.set_xlabel("Date")
        ax.set_ylabel("Price (USD)")
        ax.set_title(f"{selected_stock} - Moving Averages")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        st.pyplot(fig)

# ============ PAGE: Daily Returns ============
elif page == "Daily Returns":
    st.header("📊 Daily Returns Analysis")
    
    selected_stocks = st.multiselect("Select Stocks", list(stocks.keys()), default=list(stocks.keys()))
    
    if selected_stocks:
        # Calculate returns
        returns_data = {}
        for stock in selected_stocks:
            df = stocks[stock].copy()
            df['returns'] = df['close'].pct_change() * 100
            returns_data[stock] = df
        
        # Plot returns
        fig, ax = plt.subplots(figsize=(12, 6))
        
        for stock in selected_stocks:
            df = returns_data[stock]
            ax.plot(df['date'], df['returns'], label=stock, alpha=0.7, linewidth=1)
        
        ax.set_xlabel("Date")
        ax.set_ylabel("Return (%)")
        ax.set_title("Daily Returns (%)")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        st.pyplot(fig)
        
        # Statistics
        st.subheader("Returns Statistics")
        stats = []
        for stock in selected_stocks:
            df = returns_data[stock]
            stats.append({
                'Stock': stock,
                'Mean Return': f"{df['returns'].mean():.4f}%",
                'Std Dev': f"{df['returns'].std():.4f}%",
                'Min Return': f"{df['returns'].min():.4f}%",
                'Max Return': f"{df['returns'].max():.4f}%"
            })
        
        st.dataframe(pd.DataFrame(stats), use_container_width=True)

# ============ PAGE: Correlation Analysis ============
elif page == "Correlation Analysis":
    st.header("🔗 Correlation Analysis")
    
    # Prepare data for correlation
    correlation_data = {}
    for stock, df in stocks.items():
        correlation_data[stock] = df.set_index('date')['close']
    
    corr_df = pd.DataFrame(correlation_data)
    corr_matrix = corr_df.corr()
    
    # Create correlation heatmap
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='RdYlGn', center=0.8, 
                ax=ax, cbar_kws={'label': 'Correlation'})
    ax.set_title("Stock Price Correlation Matrix")
    plt.tight_layout()
    st.pyplot(fig)
    
    st.subheader("📌 Key Insights")
    
    # Strongest correlations
    strong_pairs = []
    for i in range(len(corr_matrix.columns)):
        for j in range(i+1, len(corr_matrix.columns)):
            corr_val = corr_matrix.iloc[i, j]
            strong_pairs.append({
                'Pair': f"{corr_matrix.columns[i]} - {corr_matrix.columns[j]}",
                'Correlation': f"{corr_val:.4f}"
            })
    
    strong_pairs = sorted(strong_pairs, key=lambda x: float(x['Correlation']), reverse=True)
    st.dataframe(pd.DataFrame(strong_pairs), use_container_width=True)

# ============ PAGE: Detailed Comparison ============
elif page == "Detailed Comparison":
    st.header("🔍 Detailed Stock Comparison")
    
    col1, col2 = st.columns(2)
    
    with col1:
        stock1 = st.selectbox("Stock 1", list(stocks.keys()), key="stock1")
    
    with col2:
        stock2 = st.selectbox("Stock 2", list(stocks.keys()), key="stock2", index=1)
    
    if stock1 and stock2:
        df1 = stocks[stock1].copy()
        df2 = stocks[stock2].copy()
        
        # Normalize prices to 100
        df1['normalized'] = (df1['close'] / df1['close'].iloc[0]) * 100
        df2['normalized'] = (df2['close'] / df2['close'].iloc[0]) * 100
        
        # Plot
        fig, ax = plt.subplots(figsize=(12, 6))
        ax.plot(df1['date'], df1['normalized'], label=stock1, linewidth=2)
        ax.plot(df2['date'], df2['normalized'], label=stock2, linewidth=2)
        
        ax.set_xlabel("Date")
        ax.set_ylabel("Normalized Price (Base = 100)")
        ax.set_title(f"Normalized Price Comparison: {stock1} vs {stock2}")
        ax.legend()
        ax.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()
        st.pyplot(fig)
        
        # Metrics
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(f"{stock1} Return", f"{((df1['close'].iloc[-1] - df1['close'].iloc[0]) / df1['close'].iloc[0] * 100):.2f}%")
        
        with col2:
            st.metric(f"{stock2} Return", f"{((df2['close'].iloc[-1] - df2['close'].iloc[0]) / df2['close'].iloc[0] * 100):.2f}%")
        
        with col3:
            st.metric(f"{stock1} Volatility", f"{df1['close'].pct_change().std() * 100:.2f}%")
        
        with col4:
            st.metric(f"{stock2} Volatility", f"{df2['close'].pct_change().std() * 100:.2f}%")

st.sidebar.markdown("---")
st.sidebar.info("📊 Stock Price Analysis Dashboard\n\nData: 2013-2018\nCompanies: AAPL, AMZN, GOOG, MSFT")
