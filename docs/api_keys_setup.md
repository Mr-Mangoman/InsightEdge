# API Keys Setup Guide for Indian Markets

This guide explains how to set up API keys for accessing financial data, with special focus on Indian stock markets.

## 🔑 Required API Keys

### 1. Alpha Vantage (Highly Recommended for Indian Markets)

**Why Alpha Vantage?**
- Excellent coverage of Indian stocks (NSE & BSE)
- Comprehensive fundamental data
- Real-time and historical data
- Company overview and earnings data

**Getting Your API Key:**
1. Visit: https://www.alphavantage.co/support/#api-key
2. Fill out the form with your details
3. You'll receive your API key via email instantly

**Pricing:**
- **Free Tier**: 25 requests/day, 5 requests/minute
- **Basic Plan**: $49.99/month - 1,200 requests/minute
- **Premium Plan**: $149.99/month - 1,200 requests/minute + real-time data

**Setting Up:**
```bash
# Method 1: Environment Variable (Recommended)
export ALPHA_VANTAGE_API_KEY="your_api_key_here"

# Method 2: .env file
echo "ALPHA_VANTAGE_API_KEY=your_api_key_here" >> .env

# Method 3: Pass directly to connector
connector = AlphaVantageConnector(api_key="your_api_key_here")
```

**Indian Market Support:**
- NSE stocks: Use `.NSE` suffix (e.g., `RELIANCE.NSE`)
- BSE stocks: Use `.BSE` suffix (e.g., `RELIANCE.BSE`)
- Automatic symbol normalization included
- INR currency support
- Indian financial metrics and ratios

### 2. Yahoo Finance (No API Key Required)

**Why Yahoo Finance?**
- Free access to Indian stock data
- Good coverage of NSE and BSE stocks
- Historical price data
- No rate limits (but be respectful)

**Indian Market Support:**
- NSE stocks: Use `.NS` suffix (e.g., `RELIANCE.NS`)
- BSE stocks: Use `.BO` suffix (e.g., `RELIANCE.BO`)
- Automatic symbol normalization included
- Popular Indian stocks pre-configured

**Usage:**
```python
# Automatically adds .NS for Indian stocks
connector = YahooFinanceConnector(default_exchange='NSE')
response = await connector.fetch_data('RELIANCE')  # Becomes RELIANCE.NS
```

### 3. Indian Financial News (No API Key Required)

**Sources Included:**
- Economic Times (ET)
- Business Standard
- Moneycontrol
- LiveMint
- Financial Express
- NDTV Profit

**Features:**
- RSS feed aggregation
- Indian market context analysis
- Sector-specific news filtering
- Market impact assessment

## 🇮🇳 Indian Market Specific Setup

### Popular Indian Stocks Supported

**Large Cap Stocks:**
```python
NIFTY_50_SAMPLES = [
    'RELIANCE',    # Reliance Industries
    'TCS',         # Tata Consultancy Services
    'HDFCBANK',    # HDFC Bank
    'INFY',        # Infosys
    'HINDUNILVR',  # Hindustan Unilever
    'ICICIBANK',   # ICICI Bank
    'KOTAKBANK',   # Kotak Mahindra Bank
    'BHARTIARTL',  # Bharti Airtel
    'ITC',         # ITC Limited
    'SBIN',        # State Bank of India
    'BAJFINANCE',  # Bajaj Finance
    'ASIANPAINT',  # Asian Paints
    'MARUTI',      # Maruti Suzuki
    'AXISBANK',    # Axis Bank
    'LT'           # Larsen & Toubro
]
```

### Exchange Configuration

**NSE (National Stock Exchange):**
- Primary exchange for most large-cap stocks
- Better liquidity for popular stocks
- Default choice for most applications

**BSE (Bombay Stock Exchange):**
- Older exchange with more listed companies
- Good for mid-cap and small-cap stocks
- Alternative when NSE data is unavailable

### Sector-Specific Configuration

**Banking Sector:**
```python
BANKING_STOCKS = ['HDFCBANK', 'ICICIBANK', 'KOTAKBANK', 'AXISBANK', 'SBIN']
```

**IT Sector:**
```python
IT_STOCKS = ['TCS', 'INFY', 'WIPRO', 'HCLTECH', 'TECHM']
```

**FMCG Sector:**
```python
FMCG_STOCKS = ['HINDUNILVR', 'ITC', 'NESTLEIND', 'BRITANNIA']
```

## 🛠️ Environment Setup

### 1. Create .env File

```bash
# Create .env file in project root
touch .env

# Add your API keys
cat << EOF >> .env
# Alpha Vantage API Key (for comprehensive Indian market data)
ALPHA_VANTAGE_API_KEY=your_alpha_vantage_key_here

# Optional: Other API keys for future use
# FINNHUB_API_KEY=your_finnhub_key_here
# QUANDL_API_KEY=your_quandl_key_here
EOF
```

### 2. Load Environment Variables

**Python (using python-dotenv):**
```python
from dotenv import load_dotenv
import os

load_dotenv()
api_key = os.getenv('ALPHA_VANTAGE_API_KEY')
```

**Shell:**
```bash
# Load from .env file
source .env

# Or export directly
export ALPHA_VANTAGE_API_KEY="your_key_here"
```

### 3. Verify Setup

```python
import os
from src.ingestion.connectors import AlphaVantageConnector

# Check if API key is available
api_key = os.getenv('ALPHA_VANTAGE_API_KEY')
if api_key:
    print(f"✅ Alpha Vantage API key found: {api_key[:8]}...")
    
    # Test connection
    connector = AlphaVantageConnector()
    # Test with a simple request
else:
    print("❌ Alpha Vantage API key not found")
```

## 📊 Usage Examples

### Basic Indian Stock Data

```python
import asyncio
from src.ingestion.connectors import AlphaVantageConnector, YahooFinanceConnector

async def get_indian_stock_data():
    # Alpha Vantage (comprehensive data)
    alpha_connector = AlphaVantageConnector(preferred_exchange='NSE')
    
    async with alpha_connector:
        response = await alpha_connector.fetch_data(
            'RELIANCE',
            data_types=['quote', 'daily', 'overview'],
            exchange='NSE'
        )
        
        if response.success:
            data = response.data
            print(f"Reliance Price: ₹{data['current_price']['price']}")
            print(f"Market Cap: ₹{data['company_info']['market_cap']:,}")
    
    # Yahoo Finance (free alternative)
    yahoo_connector = YahooFinanceConnector(default_exchange='NSE')
    
    async with yahoo_connector:
        response = await yahoo_connector.fetch_data('TCS')
        
        if response.success:
            data = response.data
            print(f"TCS Price: ₹{data['current_price']['price']}")

# Run the example
asyncio.run(get_indian_stock_data())
```

### Indian Market News Analysis

```python
from src.ingestion.connectors import IndianNewsConnector

async def get_market_news():
    connector = IndianNewsConnector()
    
    async with connector:
        # Get news about RBI policy
        response = await connector.fetch_data(
            'RBI POLICY',
            max_articles=10,
            hours_back=48,
            market_focus=True
        )
        
        if response.success:
            articles = response.data['articles']
            for article in articles[:3]:
                print(f"📰 {article['title']}")
                print(f"   Impact: {article['market_impact']}")
                print(f"   Sectors: {', '.join(article['sector_tags'])}")

asyncio.run(get_market_news())
```

## 🚨 Rate Limiting & Best Practices

### Alpha Vantage Rate Limits

**Free Tier:**
- 25 requests per day
- 5 requests per minute
- Automatically handled by connector

**Best Practices:**
```python
# Use appropriate rate limiting
rate_config = RateLimitConfig(
    requests_per_second=0.2,  # Conservative for free tier
    requests_per_minute=5,
    burst_size=2
)

connector = AlphaVantageConnector(rate_limit_config=rate_config)
```

### Yahoo Finance Best Practices

**Respectful Usage:**
```python
# Conservative rate limiting
rate_config = RateLimitConfig(
    requests_per_second=2.0,  # Don't overwhelm the service
    requests_per_minute=100,
    burst_size=5
)

connector = YahooFinanceConnector(rate_limit_config=rate_config)
```

## 🔧 Troubleshooting

### Common Issues

**1. Alpha Vantage API Key Issues:**
```
Error: "Invalid API call"
Solution: Check if API key is correct and not expired
```

**2. Rate Limit Exceeded:**
```
Error: "API call frequency is too high"
Solution: Reduce request frequency or upgrade to paid plan
```

**3. Indian Stock Symbol Issues:**
```
Error: "Invalid symbol"
Solution: Use correct exchange suffix (.NSE or .BSE)
```

**4. Yahoo Finance Connection Issues:**
```
Error: "Connection timeout"
Solution: Check internet connection and retry with longer timeout
```

### Debug Mode

```python
import logging

# Enable debug logging
logging.basicConfig(level=logging.DEBUG)

# Test connector with debug info
connector = AlphaVantageConnector()
health_info = connector.get_health_info()
print(f"Connector Status: {health_info}")
```

## 📈 Monitoring & Optimization

### Track API Usage

```python
class APIUsageTracker:
    def __init__(self):
        self.requests_made = 0
        self.successful_requests = 0
        self.failed_requests = 0
    
    def log_request(self, success: bool):
        self.requests_made += 1
        if success:
            self.successful_requests += 1
        else:
            self.failed_requests += 1
    
    def get_stats(self):
        success_rate = (self.successful_requests / self.requests_made) * 100
        return {
            'total_requests': self.requests_made,
            'success_rate': f"{success_rate:.1f}%",
            'failed_requests': self.failed_requests
        }
```

### Optimize for Indian Markets

**1. Cache Popular Stocks:**
```python
# Cache frequently requested Indian stocks
CACHE_SYMBOLS = ['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'HINDUNILVR']
```

**2. Batch Requests:**
```python
# Request multiple stocks in sequence with proper delays
async def fetch_multiple_stocks(symbols):
    results = {}
    for symbol in symbols:
        result = await connector.fetch_data(symbol)
        results[symbol] = result
        await asyncio.sleep(1)  # Respect rate limits
    return results
```

**3. Use Appropriate Data Types:**
```python
# For real-time trading
data_types = ['quote', 'intraday']

# For fundamental analysis
data_types = ['quote', 'overview', 'earnings']

# For technical analysis
data_types = ['quote', 'daily']
```

This setup will give you comprehensive access to Indian stock market data with proper rate limiting and error handling!