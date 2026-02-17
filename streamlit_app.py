import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import plotly.graph_objects as go
import os
import logging
from pathlib import Path
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Set page config
st.set_page_config(page_title="Stock Price Analysis", layout="wide")
st.title("📈 S&P 500 Stock Price Analysis")

# ============ DEPLOYMENT-SAFE DATA LOADING ============

def get_data_dir():
    """Get data directory path (cross-platform compatible)"""
    # Use relative path compatible with both local and Streamlit Cloud
    current_path = Path(__file__).parent if Path(__file__).parent != Path('.') else Path('.')
    data_dir = current_path / 'individual_stocks_5yr'
    
    # Fallback to current working directory
    if not data_dir.exists():
        data_dir = Path('.') / 'individual_stocks_5yr'
    
    return data_dir

@st.cache_data
def load_data():
    """Load all available stock data with error handling"""
    data_dir = get_data_dir()
    
    try:
        logger.info(f"Loading data from: {data_dir}")
        
        if not data_dir.exists():
            st.error(f"❌ Data directory not found: {data_dir}")
            st.info("📁 Expected structure: individual_stocks_5yr/ with CSV files")
            return pd.DataFrame()
        
        # Get all CSV files
        csv_files = list(data_dir.glob('*.csv'))
        
        if not csv_files:
            st.error("❌ No CSV files found in data directory")
            return pd.DataFrame()
        
        logger.info(f"Found {len(csv_files)} CSV files")
        
        all_data = pd.DataFrame()
        failed_files = []
        
        for file in csv_files:
            try:
                df = pd.read_csv(file)
                
                # Validate required columns
                required_cols = ['date', 'close']
                missing_cols = [col for col in required_cols if col not in df.columns]
                
                if missing_cols:
                    logger.warning(f"Skipping {file.name}: missing columns {missing_cols}")
                    failed_files.append(f"{file.name} (missing {missing_cols})")
                    continue
                
                # Convert date column
                try:
                    df['date'] = pd.to_datetime(df['date'])
                except Exception as e:
                    logger.warning(f"Could not parse dates in {file.name}: {e}")
                    df['date'] = pd.to_datetime(df['date'], errors='coerce')
                
                # Add ticker name
                ticker = file.stem.replace('_data', '')
                df['ticker'] = ticker
                
                all_data = pd.concat([all_data, df], ignore_index=True)
                
            except Exception as e:
                logger.error(f"Error loading {file.name}: {e}")
                failed_files.append(f"{file.name} ({str(e)})")
                continue
        
        if not all_data.empty:
            logger.info(f"Successfully loaded {len(all_data)} records")
            
            # Show warnings if any files failed
            if failed_files:
                with st.sidebar.expander("⚠️ Data Loading Warnings"):
                    for msg in failed_files:
                        st.warning(f"Skipped: {msg}")
        else:
            st.error("❌ No data could be loaded from any CSV file")
        
        return all_data
        
    except Exception as e:
        logger.error(f"Fatal error in load_data: {e}")
        st.error(f"❌ Error loading data: {e}")
        return pd.DataFrame()

@st.cache_data
def load_individual_stocks():
    """Load individual stock data with error handling"""
    data_dir = get_data_dir()
    stocks = {}
    
    try:
        if not data_dir.exists():
            return stocks
        
        csv_files = list(data_dir.glob('*_data.csv'))
        
        for file in csv_files:
            try:
                df = pd.read_csv(file)
                
                # Validate required columns
                if 'date' not in df.columns or 'close' not in df.columns:
                    logger.warning(f"Skipping {file.name}: missing required columns")
                    continue
                
                # Convert date column
                try:
                    df['date'] = pd.to_datetime(df['date'])
                except:
                    df['date'] = pd.to_datetime(df['date'], errors='coerce')
                
                ticker = file.stem.replace('_data', '')
                stocks[ticker] = df.sort_values('date').reset_index(drop=True)
                
            except Exception as e:
                logger.warning(f"Error loading {file.name}: {e}")
                continue
        
        logger.info(f"Loaded {len(stocks)} individual stocks")
        return stocks
        
    except Exception as e:
        logger.error(f"Error in load_individual_stocks: {e}")
        return stocks

# Load data
try:
    all_data = load_data()
    stocks = load_individual_stocks()
except Exception as e:
    logger.error(f"Critical error during data loading: {e}")
    st.error(f"❌ Failed to load data: {e}")
    st.stop()

# Check if data was loaded successfully
if all_data.empty or not stocks:
    st.warning("⚠️ No data available. Please ensure CSV files exist in 'individual_stocks_5yr/' directory.")
    st.stop()

# ============ PAGE: Navigation ============
st.sidebar.header("Navigation")

page = st.sidebar.radio("Select Analysis", [
    "Overview",
    "Stock Prices",
    "Moving Averages",
    "Daily Returns",
    "Correlation Analysis",
    "Detailed Comparison"
])

# ============ PAGE: Overview ============
if page == "Overview":
    st.header("📊 Data Overview")
    
    try:
        # Validate data structure
        if 'date' not in all_data.columns:
            st.error("❌ 'date' column not found in data")
        else:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Records", len(all_data))
            with col2:
                st.metric("Date Range", f"{all_data['date'].min().date()} to {all_data['date'].max().date()}")
            with col3:
                ticker_count = all_data['ticker'].nunique() if 'ticker' in all_data.columns else len(stocks)
                st.metric("Companies", ticker_count)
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
                
    except Exception as e:
        logger.error(f"Error in Overview page: {e}")
        st.error(f"❌ Error rendering overview: {e}")

# ============ PAGE: Stock Prices ============
elif page == "Stock Prices":
    st.header("💹 Stock Price Trends")
    
    try:
        if not stocks:
            st.error("❌ No stock data available")
        else:
            selected_stocks = st.multiselect(
                "Select Stocks", 
                list(stocks.keys()), 
                default=list(stocks.keys())[:5]  # Default to first 5
            )
            
            if selected_stocks:
                # Validate selected stocks
                valid_stocks = [s for s in selected_stocks if s in stocks]
                
                if not valid_stocks:
                    st.error("❌ Selected stocks not found in data")
                else:
                    # Create matplotlib figure
                    fig, ax = plt.subplots(figsize=(14, 7))
                    
                    colors = {}
                    for i, stock in enumerate(valid_stocks):
                        colors[stock] = plt.cm.tab20(i / len(valid_stocks))
                    
                    for stock in valid_stocks:
                        df = stocks[stock]
                        if 'close' in df.columns and len(df) > 0:
                            ax.plot(df['date'], df['close'], label=stock, linewidth=2, color=colors.get(stock))
                        else:
                            logger.warning(f"Stock {stock} missing 'close' column or empty")
                    
                    ax.set_xlabel("Date")
                    ax.set_ylabel("Price (USD)")
                    ax.set_title("Stock Closing Prices Over Time")
                    ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
                    ax.grid(True, alpha=0.3)
                    plt.xticks(rotation=45)
                    plt.tight_layout()
                    
                    st.pyplot(fig)
                    
                    # Stats table
                    st.subheader("Stock Statistics")
                    stats_data = []
                    for stock in valid_stocks:
                        df = stocks[stock]
                        if 'close' in df.columns and len(df) > 0:
                            try:
                                stats_data.append({
                                    'Stock': stock,
                                    'Current Price': f"${df['close'].iloc[-1]:.2f}",
                                    'Min Price': f"${df['close'].min():.2f}",
                                    'Max Price': f"${df['close'].max():.2f}",
                                    'Avg Price': f"${df['close'].mean():.2f}",
                                    'Price Change': f"{((df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0] * 100):.2f}%"
                                })
                            except Exception as e:
                                logger.warning(f"Could not calculate stats for {stock}: {e}")
                    
                    if stats_data:
                        st.dataframe(pd.DataFrame(stats_data), use_container_width=True)
                    else:
                        st.warning("⚠️ Could not generate statistics")
                        
    except Exception as e:
        logger.error(f"Error in Stock Prices page: {e}")
        st.error(f"❌ Error: {e}")

# ============ PAGE: Moving Averages ============
elif page == "Moving Averages":
    st.header("📈 Moving Averages Analysis")
    
    try:
        if not stocks:
            st.error("❌ No stock data available")
        else:
            selected_stock = st.selectbox("Select Stock", list(stocks.keys()))
            ma_periods = st.multiselect("Select MA Periods (days)", [10, 20, 50], default=[20])
            
            if selected_stock and ma_periods:
                df = stocks[selected_stock].copy()
                
                if 'close' not in df.columns:
                    st.error(f"❌ 'close' column not found for {selected_stock}")
                else:
                    # Calculate moving averages
                    try:
                        for period in ma_periods:
                            if len(df) >= period:
                                df[f'MA_{period}'] = df['close'].rolling(window=period).mean()
                            else:
                                st.warning(f"⚠️ Not enough data for {period}-day MA")
                        
                        # Plot using Plotly
                        fig = go.Figure()
                        
                        fig.add_trace(go.Scatter(
                            x=df['date'], 
                            y=df['close'],
                            mode='lines',
                            name='Close Price',
                            line=dict(color='blue', width=2)
                        ))
                        
                        colors = {10: 'red', 20: 'orange', 50: 'green'}
                        for period in ma_periods:
                            if f'MA_{period}' in df.columns:
                                fig.add_trace(go.Scatter(
                                    x=df['date'], 
                                    y=df[f'MA_{period}'],
                                    mode='lines',
                                    name=f'MA {period}',
                                    line=dict(color=colors.get(period, 'gray'), width=2, dash='dash')
                                ))
                        
                        fig.update_layout(
                            title=f"{selected_stock} - Moving Averages",
                            xaxis_title="Date",
                            yaxis_title="Price (USD)",
                            hovermode='x unified',
                            height=600
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                    except Exception as e:
                        logger.error(f"Error calculating moving averages: {e}")
                        st.error(f"❌ Error: {e}")
                        
    except Exception as e:
        logger.error(f"Error in Moving Averages page: {e}")
        st.error(f"❌ Error: {e}")

# ============ PAGE: Daily Returns ============
elif page == "Daily Returns":
    st.header("📊 Daily Returns Analysis")
    
    try:
        if not stocks:
            st.error("❌ No stock data available")
        else:
            selected_stocks = st.multiselect(
                "Select Stocks", 
                list(stocks.keys()), 
                default=list(stocks.keys())[:3]
            )
            
            if selected_stocks:
                valid_stocks = [s for s in selected_stocks if s in stocks]
                
                if valid_stocks:
                    # Calculate returns
                    returns_data = {}
                    for stock in valid_stocks:
                        df = stocks[stock].copy()
                        if 'close' in df.columns and len(df) > 0:
                            df['returns'] = df['close'].pct_change() * 100
                            returns_data[stock] = df
                    
                    if returns_data:
                        # Plot returns
                        fig = go.Figure()
                        
                        for stock in returns_data:
                            df = returns_data[stock]
                            fig.add_trace(go.Scatter(
                                x=df['date'], 
                                y=df['returns'],
                                mode='lines',
                                name=stock,
                                opacity=0.7
                            ))
                        
                        fig.update_layout(
                            title="Daily Returns (%)",
                            xaxis_title="Date",
                            yaxis_title="Return (%)",
                            hovermode='x unified',
                            height=600
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Statistics
                        st.subheader("Returns Statistics")
                        stats = []
                        for stock in returns_data:
                            df = returns_data[stock]
                            stats.append({
                                'Stock': stock,
                                'Mean Return': f"{df['returns'].mean():.4f}%",
                                'Std Dev': f"{df['returns'].std():.4f}%",
                                'Min Return': f"{df['returns'].min():.4f}%",
                                'Max Return': f"{df['returns'].max():.4f}%"
                            })
                        st.dataframe(pd.DataFrame(stats), use_container_width=True)
                    else:
                        st.warning("⚠️ Could not calculate returns")
                else:
                    st.error("❌ No valid stocks selected")
                    
    except Exception as e:
        logger.error(f"Error in Daily Returns page: {e}")
        st.error(f"❌ Error: {e}")

# ============ PAGE: Correlation Analysis ============
elif page == "Correlation Analysis":
    st.header("🔗 Correlation Analysis")
    
    try:
        if not stocks:
            st.error("❌ No stock data available")
        else:
            # Prepare data for correlation
            correlation_data = {}
            for stock, df in stocks.items():
                if 'close' in df.columns and 'date' in df.columns:
                    correlation_data[stock] = df.set_index('date')['close']
            
            if len(correlation_data) < 2:
                st.error("❌ Need at least 2 stocks for correlation analysis")
            else:
                corr_df = pd.DataFrame(correlation_data)
                corr_matrix = corr_df.corr()
                
                # Create correlation heatmap using Plotly
                fig = go.Figure(data=go.Heatmap(
                    z=corr_matrix.values,
                    x=list(corr_matrix.columns),
                    y=list(corr_matrix.index),
                    colorscale='RdYlGn',
                    zmid=0.8,
                    text=np.round(corr_matrix.values, 2),
                    texttemplate='%{text:.2f}',
                    textfont={"size": 10}
                ))
                
                fig.update_layout(
                    title="Stock Price Correlation Matrix",
                    height=600,
                    width=700
                )
                
                st.plotly_chart(fig, use_container_width=True)
                
                # Interpretation
                st.subheader("📌 Key Insights")
                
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
                
    except Exception as e:
        logger.error(f"Error in Correlation Analysis page: {e}")
        st.error(f"❌ Error: {e}")

# ============ PAGE: Detailed Comparison ============
elif page == "Detailed Comparison":
    st.header("🔍 Detailed Stock Comparison")
    
    try:
        if not stocks or len(stocks) < 2:
            st.error("❌ Need at least 2 stocks for comparison")
        else:
            col1, col2 = st.columns(2)
            
            stock_list = list(stocks.keys())
            with col1:
                stock1 = st.selectbox("Stock 1", stock_list, key="stock1")
            
            with col2:
                stock2_default = stock_list[1] if len(stock_list) > 1 else stock_list[0]
                stock2 = st.selectbox("Stock 2", stock_list, key="stock2", 
                                     index=stock_list.index(stock2_default) if stock2_default in stock_list else 0)
            
            if stock1 and stock2 and stock1 != stock2:
                df1 = stocks[stock1].copy()
                df2 = stocks[stock2].copy()
                
                if 'close' not in df1.columns or 'close' not in df2.columns:
                    st.error("❌ Missing 'close' column in selected stocks")
                else:
                    try:
                        # Normalize prices to 100
                        df1['normalized'] = (df1['close'] / df1['close'].iloc[0]) * 100
                        df2['normalized'] = (df2['close'] / df2['close'].iloc[0]) * 100
                        
                        # Plot
                        fig = go.Figure()
                        
                        fig.add_trace(go.Scatter(
                            x=df1['date'], 
                            y=df1['normalized'],
                            mode='lines',
                            name=stock1,
                            line=dict(width=2)
                        ))
                        
                        fig.add_trace(go.Scatter(
                            x=df2['date'], 
                            y=df2['normalized'],
                            mode='lines',
                            name=stock2,
                            line=dict(width=2)
                        ))
                        
                        fig.update_layout(
                            title=f"Normalized Price Comparison: {stock1} vs {stock2}",
                            xaxis_title="Date",
                            yaxis_title="Normalized Price (Base = 100)",
                            hovermode='x unified',
                            height=600
                        )
                        
                        st.plotly_chart(fig, use_container_width=True)
                        
                        # Metrics
                        col1, col2, col3, col4 = st.columns(4)
                        
                        try:
                            ret1 = ((df1['close'].iloc[-1] - df1['close'].iloc[0]) / df1['close'].iloc[0] * 100)
                            ret2 = ((df2['close'].iloc[-1] - df2['close'].iloc[0]) / df2['close'].iloc[0] * 100)
                            vol1 = df1['close'].pct_change().std() * 100
                            vol2 = df2['close'].pct_change().std() * 100
                            
                            with col1:
                                st.metric(f"{stock1} Return", f"{ret1:.2f}%")
                            with col2:
                                st.metric(f"{stock2} Return", f"{ret2:.2f}%")
                            with col3:
                                st.metric(f"{stock1} Volatility", f"{vol1:.2f}%")
                            with col4:
                                st.metric(f"{stock2} Volatility", f"{vol2:.2f}%")
                        except Exception as e:
                            logger.warning(f"Could not calculate metrics: {e}")
                            st.warning("⚠️ Could not calculate all metrics")
                            
                    except Exception as e:
                        logger.error(f"Error in comparison: {e}")
                        st.error(f"❌ Error: {e}")
            elif stock1 == stock2:
                st.warning("⚠️ Please select different stocks for comparison")
                
    except Exception as e:
        logger.error(f"Error in Detailed Comparison page: {e}")
        st.error(f"❌ Error: {e}")

# Sidebar footer
st.sidebar.markdown("---")
st.sidebar.info(
    f"""
    📊 **Stock Price Analysis Dashboard**
    
    📁 **Data**: individual_stocks_5yr/
    📈 **Stocks Loaded**: {len(stocks)}
    📅 **Records**: {len(all_data):,}
    
    ✅ **Deployment Status**: Ready for Streamlit Cloud
    """
)
