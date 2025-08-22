"""
Comprehensive demonstration of data connectors for Indian stock markets.

This script shows how to use Alpha Vantage, Yahoo Finance, and Indian News
connectors to gather comprehensive data about Indian companies listed on
NSE and BSE exchanges.
"""

import asyncio
import os
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.connectors import (
    AlphaVantageConnector, YahooFinanceConnector, IndianNewsConnector
)


# Popular Indian stocks for demonstration
INDIAN_STOCKS = {
    'RELIANCE': 'Reliance Industries Limited',
    'TCS': 'Tata Consultancy Services',
    'HDFCBANK': 'HDFC Bank Limited',
    'INFY': 'Infosys Limited',
    'HINDUNILVR': 'Hindustan Unilever Limited',
    'ICICIBANK': 'ICICI Bank Limited',
    'KOTAKBANK': 'Kotak Mahindra Bank',
    'BHARTIARTL': 'Bharti Airtel Limited',
    'ITC': 'ITC Limited',
    'SBIN': 'State Bank of India'
}


async def demo_alpha_vantage_connector():
    """Demonstrate Alpha Vantage connector for Indian stocks."""
    print("🇮🇳 Alpha Vantage Indian Markets Demo")
    print("=" * 50)
    
    # Check if API key is available
    api_key = os.getenv('ALPHA_VANTAGE_API_KEY')
    if not api_key:
        print("❌ Alpha Vantage API key not found!")
        print("   Please set ALPHA_VANTAGE_API_KEY environment variable")
        print("   Get your free API key from: https://www.alphavantage.co/support/#api-key")
        print("   Free tier: 25 requests/day, 5 requests/minute")
        print()
        return
    
    try:
        connector = AlphaVantageConnector(api_key=api_key, preferred_exchange='NSE')
        
        async with connector:
            print(f"📊 Connector Status: {connector.get_status().value}")
            print(f"🏥 Health Info: {connector.get_health_info()}")
            print()
            
            # Test with Reliance Industries
            stock_symbol = 'RELIANCE'
            company_name = INDIAN_STOCKS[stock_symbol]
            
            print(f"Fetching Alpha Vantage data for {stock_symbol} ({company_name})...")
            print("-" * 60)
            
            response = await connector.fetch_data(
                stock_symbol,
                data_types=['quote', 'daily', 'overview'],
                exchange='NSE'
            )
            
            if response.success:
                data = response.data
                print(f"✅ Success! Retrieved data for {data.get('symbol', stock_symbol)}")
                
                # Current price information
                current_price = data.get('current_price', {})
                if current_price:
                    price = current_price.get('price')
                    change = current_price.get('change')
                    change_pct = current_price.get('change_percent')
                    volume = current_price.get('volume')
                    
                    print(f"   Current Price: ₹{price:.2f}" if price else "   Current Price: N/A")
                    print(f"   Change: ₹{change:.2f} ({change_pct:.2f}%)" if change and change_pct else "   Change: N/A")
                    print(f"   Volume: {volume:,}" if volume else "   Volume: N/A")
                    print(f"   Exchange: {data.get('exchange', 'Unknown')}")
                    print(f"   Currency: {data.get('currency', 'INR')}")
                
                # Company information
                company_info = data.get('company_info', {})
                if company_info:
                    print(f"   Company: {company_info.get('name', 'Unknown')}")
                    print(f"   Sector: {company_info.get('sector', 'Unknown')}")
                    print(f"   Industry: {company_info.get('industry', 'Unknown')}")
                    print(f"   Market Cap: ₹{company_info.get('market_cap', 0):,}" if company_info.get('market_cap') else "   Market Cap: N/A")
                    print(f"   P/E Ratio: {company_info.get('pe_ratio', 'N/A')}")
                    print(f"   Dividend Yield: {company_info.get('dividend_yield', 'N/A')}")
                
                # Price history
                price_history = data.get('price_history', [])
                if price_history:
                    print(f"   Price History: {len(price_history)} data points")
                    print("   Recent Prices:")
                    for price_point in price_history[:5]:  # Last 5 days
                        date = price_point.get('date')
                        close = price_point.get('close')
                        volume = price_point.get('volume')
                        print(f"     {date}: ₹{close:.2f} (Vol: {volume:,})" if close and volume else f"     {date}: ₹{close:.2f}")
                
            else:
                print(f"❌ Failed: {response.error_message}")
                if "API call frequency" in response.error_message:
                    print("   💡 Tip: Alpha Vantage free tier has rate limits (5 requests/minute)")
                elif "Invalid API call" in response.error_message:
                    print("   💡 Tip: Check if the stock symbol is correct for Alpha Vantage")
                
    except ValueError as e:
        print(f"❌ Configuration Error: {e}")
    except Exception as e:
        print(f"💥 Exception: {e}")
    
    print()


async def demo_yahoo_finance_indian():
    """Demonstrate Yahoo Finance connector for Indian stocks."""
    print("📈 Yahoo Finance Indian Markets Demo")
    print("=" * 50)
    
    connector = YahooFinanceConnector(default_exchange='NSE')
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        
        # Test with multiple Indian stocks
        test_stocks = ['RELIANCE', 'TCS', 'HDFCBANK']
        
        for stock_symbol in test_stocks:
            company_name = INDIAN_STOCKS.get(stock_symbol, 'Unknown Company')
            
            print(f"\nFetching Yahoo Finance data for {stock_symbol} ({company_name})...")
            print("-" * 60)
            
            try:
                response = await connector.fetch_data(
                    stock_symbol,
                    data_types=['quote', 'chart'],
                    exchange='NSE',
                    period='1mo'
                )
                
                if response.success:
                    data = response.data
                    print(f"✅ Success! Symbol: {data.get('symbol', stock_symbol)}")
                    
                    # Current price info
                    current_price = data.get('current_price', {})
                    if current_price:
                        price = current_price.get('price')
                        change = current_price.get('change')
                        change_pct = current_price.get('change_percent')
                        market_cap = current_price.get('market_cap')
                        
                        print(f"   Current Price: ₹{price:.2f}" if price else "   Current Price: N/A")
                        print(f"   Change: ₹{change:.2f} ({change_pct:.2f}%)" if change and change_pct else "   Change: N/A")
                        print(f"   Market Cap: ₹{market_cap:,.0f}" if market_cap else "   Market Cap: N/A")
                    
                    # Company info
                    company_info = data.get('company_info', {})
                    if company_info:
                        print(f"   Company: {company_info.get('name', 'Unknown')}")
                        print(f"   Sector: {company_info.get('sector', 'Unknown')}")
                        print(f"   Exchange: {company_info.get('exchange', 'Unknown')}")
                    
                    # Price history summary
                    price_history = data.get('price_history', [])
                    if price_history:
                        print(f"   Price History: {len(price_history)} data points (1 month)")
                        
                        # Calculate some basic statistics
                        closes = [p.get('close', 0) for p in price_history if p.get('close')]
                        if closes:
                            high_price = max(closes)
                            low_price = min(closes)
                            avg_price = sum(closes) / len(closes)
                            print(f"   Month High: ₹{high_price:.2f}")
                            print(f"   Month Low: ₹{low_price:.2f}")
                            print(f"   Month Avg: ₹{avg_price:.2f}")
                
                else:
                    print(f"❌ Failed: {response.error_message}")
                    if "Invalid ticker" in response.error_message:
                        print(f"   💡 Tip: Trying with .NS suffix: {stock_symbol}.NS")
                
            except Exception as e:
                print(f"💥 Exception: {e}")
    
    print()


async def demo_indian_news_connector():
    """Demonstrate Indian News connector."""
    print("📰 Indian Financial News Demo")
    print("=" * 50)
    
    connector = IndianNewsConnector()
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        
        # Test with Indian market topics
        test_topics = ['RELIANCE', 'NIFTY', 'RBI POLICY']
        
        for topic in test_topics:
            print(f"\nFetching Indian financial news for: {topic}")
            print("-" * 60)
            
            try:
                response = await connector.fetch_data(
                    topic,
                    max_articles=5,
                    hours_back=72,  # 3 days
                    market_focus=True
                )
                
                if response.success:
                    data = response.data
                    articles = data.get('articles', [])
                    summary = data.get('summary', {})
                    market_context = data.get('market_context', {})
                    
                    print(f"✅ Success! Found {len(articles)} articles")
                    print(f"   Sources: {summary.get('sources_count', 0)}")
                    
                    # Show articles
                    for i, article in enumerate(articles[:3], 1):
                        title = article.get('title', 'No title')
                        source = article.get('source', 'Unknown')
                        relevance = article.get('relevance_score', 0)
                        market_impact = article.get('market_impact', 'low')
                        sector_tags = article.get('sector_tags', [])
                        
                        print(f"   {i}. {title[:70]}..." if len(title) > 70 else f"   {i}. {title}")
                        print(f"      Source: {source} | Impact: {market_impact} | Relevance: {relevance:.1f}")
                        if sector_tags:
                            print(f"      Sectors: {', '.join(sector_tags)}")
                    
                    # Market context
                    if market_context:
                        print("   Market Context:")
                        exchanges = market_context.get('most_mentioned_exchanges', [])
                        indices = market_context.get('most_mentioned_indices', [])
                        sectors = market_context.get('most_mentioned_sectors', [])
                        
                        if exchanges:
                            print(f"     Exchanges: {', '.join([f'{ex[0]}({ex[1]})' for ex in exchanges])}")
                        if indices:
                            print(f"     Indices: {', '.join([f'{idx[0]}({idx[1]})' for idx in indices])}")
                        if sectors:
                            print(f"     Sectors: {', '.join([f'{sec[0]}({sec[1]})' for sec in sectors])}")
                    
                    # Sentiment and impact summary
                    sentiment_dist = summary.get('sentiment_distribution', {})
                    impact_summary = summary.get('market_impact_summary', {})
                    
                    if sentiment_dist:
                        total = sum(sentiment_dist.values())
                        if total > 0:
                            pos_pct = (sentiment_dist.get('positive', 0) / total) * 100
                            neg_pct = (sentiment_dist.get('negative', 0) / total) * 100
                            print(f"   Sentiment: {pos_pct:.0f}% positive, {neg_pct:.0f}% negative")
                    
                    if impact_summary:
                        high_impact = impact_summary.get('high', 0)
                        medium_impact = impact_summary.get('medium', 0)
                        print(f"   Impact: {high_impact} high, {medium_impact} medium impact articles")
                
                else:
                    print(f"❌ Failed: {response.error_message}")
                    
            except Exception as e:
                print(f"💥 Exception: {e}")
    
    print()


async def demo_comprehensive_indian_analysis():
    """Demonstrate comprehensive analysis for an Indian stock."""
    print("🔍 Comprehensive Indian Stock Analysis Demo")
    print("=" * 60)
    
    stock_symbol = 'RELIANCE'
    company_name = INDIAN_STOCKS[stock_symbol]
    
    print(f"Performing comprehensive analysis for {stock_symbol} ({company_name})")
    print()
    
    # Initialize connectors
    yahoo_connector = YahooFinanceConnector(default_exchange='NSE')
    indian_news_connector = IndianNewsConnector()
    
    # Check for Alpha Vantage
    alpha_connector = None
    if os.getenv('ALPHA_VANTAGE_API_KEY'):
        alpha_connector = AlphaVantageConnector(preferred_exchange='NSE')
    
    try:
        # Gather data from available sources
        tasks = []
        
        # Yahoo Finance data
        tasks.append(yahoo_connector.fetch_data(
            stock_symbol,
            data_types=['quote', 'chart'],
            exchange='NSE'
        ))
        
        # Indian news data
        tasks.append(indian_news_connector.fetch_data(
            stock_symbol,
            max_articles=10,
            hours_back=48
        ))
        
        # Alpha Vantage data (if available)
        if alpha_connector:
            tasks.append(alpha_connector.fetch_data(
                stock_symbol,
                data_types=['quote', 'overview'],
                exchange='NSE'
            ))
        
        # Execute all tasks
        async with yahoo_connector, indian_news_connector:
            if alpha_connector:
                async with alpha_connector:
                    results = await asyncio.gather(*tasks, return_exceptions=True)
            else:
                results = await asyncio.gather(*tasks, return_exceptions=True)
        
        yahoo_result = results[0]
        news_result = results[1]
        alpha_result = results[2] if len(results) > 2 else None
        
        # Compile comprehensive report
        print("📋 Comprehensive Stock Analysis Report")
        print("-" * 50)
        
        # Basic information
        print(f"Stock: {stock_symbol} ({company_name})")
        print(f"Exchange: NSE (National Stock Exchange)")
        print(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()
        
        # Price information from Yahoo Finance
        if isinstance(yahoo_result, Exception):
            print(f"⚠️  Yahoo Finance error: {yahoo_result}")
        elif yahoo_result.success:
            yahoo_data = yahoo_result.data
            current_price = yahoo_data.get('current_price', {})
            company_info = yahoo_data.get('company_info', {})
            
            print("💰 Current Market Data (Yahoo Finance):")
            if current_price:
                print(f"   Price: ₹{current_price.get('price', 0):.2f}")
                print(f"   Change: ₹{current_price.get('change', 0):.2f} ({current_price.get('change_percent', 0):.2f}%)")
                print(f"   Volume: {current_price.get('volume', 0):,}")
                print(f"   Market Cap: ₹{current_price.get('market_cap', 0):,.0f}" if current_price.get('market_cap') else "   Market Cap: N/A")
            
            if company_info:
                print(f"   Sector: {company_info.get('sector', 'Unknown')}")
                print(f"   Industry: {company_info.get('industry', 'Unknown')}")
        
        # Additional data from Alpha Vantage
        if alpha_result and not isinstance(alpha_result, Exception) and alpha_result.success:
            alpha_data = alpha_result.data
            alpha_company_info = alpha_data.get('company_info', {})
            
            print("\n📊 Fundamental Data (Alpha Vantage):")
            if alpha_company_info:
                pe_ratio = alpha_company_info.get('pe_ratio')
                dividend_yield = alpha_company_info.get('dividend_yield')
                book_value = alpha_company_info.get('book_value')
                roe = alpha_company_info.get('return_on_equity')
                
                print(f"   P/E Ratio: {pe_ratio}" if pe_ratio else "   P/E Ratio: N/A")
                print(f"   Dividend Yield: {dividend_yield:.2f}%" if dividend_yield else "   Dividend Yield: N/A")
                print(f"   Book Value: ₹{book_value:.2f}" if book_value else "   Book Value: N/A")
                print(f"   ROE: {roe:.2f}%" if roe else "   ROE: N/A")
        
        # News sentiment analysis
        if isinstance(news_result, Exception):
            print(f"\n⚠️  News analysis error: {news_result}")
        elif news_result.success:
            news_data = news_result.data
            articles = news_data.get('articles', [])
            summary = news_data.get('summary', {})
            
            print(f"\n📰 News Sentiment Analysis ({len(articles)} articles):")
            
            sentiment_dist = summary.get('sentiment_distribution', {})
            if sentiment_dist:
                total = sum(sentiment_dist.values())
                if total > 0:
                    pos_pct = (sentiment_dist.get('positive', 0) / total) * 100
                    neg_pct = (sentiment_dist.get('negative', 0) / total) * 100
                    neu_pct = (sentiment_dist.get('neutral', 0) / total) * 100
                    print(f"   Positive: {pos_pct:.0f}% | Negative: {neg_pct:.0f}% | Neutral: {neu_pct:.0f}%")
            
            impact_summary = summary.get('market_impact_summary', {})
            if impact_summary:
                high = impact_summary.get('high', 0)
                medium = impact_summary.get('medium', 0)
                low = impact_summary.get('low', 0)
                print(f"   Market Impact: {high} high, {medium} medium, {low} low impact articles")
            
            # Recent headlines
            print("   Recent Headlines:")
            for i, article in enumerate(articles[:3], 1):
                title = article.get('title', 'No title')
                impact = article.get('market_impact', 'low')
                print(f"     {i}. {title[:60]}... [{impact} impact]" if len(title) > 60 else f"     {i}. {title} [{impact} impact]")
        
        print("\n✅ Comprehensive analysis completed!")
        print("\n💡 Investment Considerations:")
        print("   - Review fundamental metrics (P/E, ROE, Dividend Yield)")
        print("   - Monitor news sentiment and market impact")
        print("   - Consider sector performance and market conditions")
        print("   - Consult with financial advisors for investment decisions")
        
    except Exception as e:
        print(f"💥 Comprehensive analysis failed: {e}")


async def main():
    """Run all Indian market demonstrations."""
    print("🇮🇳 Indian Stock Markets Data Connectors Demo")
    print("=" * 60)
    print("This demo shows connectors optimized for Indian markets:")
    print("- Alpha Vantage: Comprehensive Indian stock data (requires API key)")
    print("- Yahoo Finance: Indian stocks with NSE/BSE support")
    print("- Indian News: Financial news from Indian publications")
    print()
    
    print("📋 Setup Instructions:")
    print("1. Alpha Vantage API Key (optional but recommended):")
    print("   - Get free API key: https://www.alphavantage.co/support/#api-key")
    print("   - Set environment variable: ALPHA_VANTAGE_API_KEY=your_key_here")
    print("   - Free tier: 25 requests/day, 5 requests/minute")
    print("2. Yahoo Finance: No API key required (public endpoints)")
    print("3. Indian News: No API key required (RSS feeds)")
    print()
    
    # Run individual demos
    await demo_alpha_vantage_connector()
    await demo_yahoo_finance_indian()
    await demo_indian_news_connector()
    
    # Run comprehensive demo
    await demo_comprehensive_indian_analysis()
    
    print("🎉 All Indian market demonstrations completed!")
    print()
    print("💡 Next Steps for Indian Markets:")
    print("- Set up Alpha Vantage API key for comprehensive data")
    print("- Implement sector-specific analysis for Indian markets")
    print("- Add support for Indian financial ratios and metrics")
    print("- Include Indian regulatory news (RBI, SEBI announcements)")
    print("- Add support for Indian mutual funds and ETFs")


if __name__ == "__main__":
    asyncio.run(main())