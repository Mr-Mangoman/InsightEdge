"""
Comprehensive demonstration of all data source connectors.

This script shows how to use SEC EDGAR, Yahoo Finance, News, and 
Press Release connectors to gather comprehensive data about companies.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.connectors import (
    SECConnector, YahooFinanceConnector, NewsConnector, PressReleaseConnector
)


async def demo_sec_connector():
    """Demonstrate SEC EDGAR connector."""
    print("🏛️ SEC EDGAR Connector Demo")
    print("=" * 40)
    
    connector = SECConnector()
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        
        # Test with Apple (AAPL)
        print("\nFetching SEC data for AAPL...")
        try:
            response = await connector.fetch_data(
                "AAPL",
                form_types=['10-K', '10-Q'],
                limit=5
            )
            
            if response.success:
                data = response.data
                print(f"✅ Success! Company: {data.get('company_name', 'Unknown')}")
                print(f"   CIK: {data.get('cik', 'Unknown')}")
                print(f"   SIC: {data.get('sic', 'Unknown')} - {data.get('sic_description', 'Unknown')}")
                print(f"   Recent Filings: {len(data.get('recent_filings', []))}")
                
                # Show recent filings
                for filing in data.get('recent_filings', [])[:3]:
                    print(f"     - {filing.get('form_type')} filed on {filing.get('filing_date')}")
                
                # Show financial metrics if available
                metrics = data.get('financial_metrics', {})
                if metrics:
                    print("   Key Financial Metrics:")
                    for metric, value in list(metrics.items())[:3]:
                        if value:
                            print(f"     - {metric}: ${value:,.0f}")
            else:
                print(f"❌ Failed: {response.error_message}")
                
        except Exception as e:
            print(f"💥 Exception: {e}")
    
    print()


async def demo_yahoo_finance_connector():
    """Demonstrate Yahoo Finance connector."""
    print("📈 Yahoo Finance Connector Demo")
    print("=" * 40)
    
    connector = YahooFinanceConnector()
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        
        # Test with Apple (AAPL)
        print("\nFetching Yahoo Finance data for AAPL...")
        try:
            response = await connector.fetch_data(
                "AAPL",
                data_types=['quote', 'chart'],
                period='1mo',
                interval='1d'
            )
            
            if response.success:
                data = response.data
                print(f"✅ Success! Symbol: {data.get('symbol', 'Unknown')}")
                
                # Current price info
                current_price = data.get('current_price', {})
                if current_price:
                    price = current_price.get('price')
                    change = current_price.get('change')
                    change_pct = current_price.get('change_percent')
                    volume = current_price.get('volume')
                    
                    print(f"   Current Price: ${price:.2f}" if price else "   Current Price: N/A")
                    print(f"   Change: ${change:.2f} ({change_pct:.2f}%)" if change and change_pct else "   Change: N/A")
                    print(f"   Volume: {volume:,}" if volume else "   Volume: N/A")
                
                # Company info
                company_info = data.get('company_info', {})
                if company_info:
                    print(f"   Company: {company_info.get('name', 'Unknown')}")
                    print(f"   Sector: {company_info.get('sector', 'Unknown')}")
                
                # Price history
                price_history = data.get('price_history', [])
                if price_history:
                    print(f"   Price History: {len(price_history)} data points")
                    recent_prices = price_history[-3:]  # Last 3 days
                    for price_point in recent_prices:
                        date = price_point.get('date', '')[:10]  # Just the date part
                        close = price_point.get('close')
                        print(f"     {date}: ${close:.2f}" if close else f"     {date}: N/A")
            else:
                print(f"❌ Failed: {response.error_message}")
                
        except Exception as e:
            print(f"💥 Exception: {e}")
    
    print()


async def demo_news_connector():
    """Demonstrate News connector."""
    print("📰 News Connector Demo")
    print("=" * 40)
    
    # Use a smaller set of RSS feeds for demo
    demo_feeds = [
        "https://feeds.finance.yahoo.com/rss/2.0/headline"
    ]
    
    connector = NewsConnector(rss_feeds=demo_feeds)
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        
        # Test with Apple (AAPL)
        print("\nFetching news for AAPL...")
        try:
            response = await connector.fetch_data(
                "AAPL",
                max_articles=5,
                hours_back=168  # 1 week
            )
            
            if response.success:
                data = response.data
                articles = data.get('articles', [])
                summary = data.get('summary', {})
                
                print(f"✅ Success! Found {len(articles)} articles")
                print(f"   Sources searched: {summary.get('sources_count', 0)}")
                
                # Show recent articles
                for i, article in enumerate(articles[:3], 1):
                    title = article.get('title', 'No title')
                    source = article.get('source', 'Unknown source')
                    relevance = article.get('relevance_score', 0)
                    
                    print(f"   {i}. {title[:60]}..." if len(title) > 60 else f"   {i}. {title}")
                    print(f"      Source: {source} | Relevance: {relevance:.1f}")
                
                # Sentiment distribution
                sentiment_dist = summary.get('sentiment_distribution', {})
                if sentiment_dist:
                    print(f"   Sentiment: {sentiment_dist.get('positive', 0)} pos, "
                          f"{sentiment_dist.get('negative', 0)} neg, "
                          f"{sentiment_dist.get('neutral', 0)} neutral")
            else:
                print(f"❌ Failed: {response.error_message}")
                
        except Exception as e:
            print(f"💥 Exception: {e}")
    
    print()


async def demo_press_release_connector():
    """Demonstrate Press Release connector."""
    print("📢 Press Release Connector Demo")
    print("=" * 40)
    
    connector = PressReleaseConnector()
    
    async with connector:
        print(f"📊 Connector Status: {connector.get_status().value}")
        
        # Test with Apple (AAPL)
        print("\nFetching press releases for AAPL...")
        try:
            response = await connector.fetch_data(
                "AAPL",
                max_releases=5,
                days_back=90  # 3 months
            )
            
            if response.success:
                data = response.data
                releases = data.get('press_releases', [])
                summary = data.get('summary', {})
                
                print(f"✅ Success! Found {len(releases)} press releases")
                print(f"   Sources searched: {summary.get('sources_searched', 0)}")
                
                # Show recent releases
                for i, release in enumerate(releases[:3], 1):
                    title = release.get('title', 'No title')
                    event_type = release.get('event_type', 'unknown')
                    source = release.get('source', 'Unknown')
                    
                    print(f"   {i}. {title[:60]}..." if len(title) > 60 else f"   {i}. {title}")
                    print(f"      Type: {event_type} | Source: {source}")
                
                # Event type distribution
                event_types = summary.get('event_types', {})
                if event_types:
                    print("   Event Types:")
                    for event_type, count in event_types.items():
                        print(f"     - {event_type}: {count}")
            else:
                print(f"❌ Failed: {response.error_message}")
                
        except Exception as e:
            print(f"💥 Exception: {e}")
    
    print()


async def demo_comprehensive_data_gathering():
    """Demonstrate gathering data from all sources for comprehensive analysis."""
    print("🔍 Comprehensive Data Gathering Demo")
    print("=" * 50)
    
    entity_id = "AAPL"
    print(f"Gathering comprehensive data for {entity_id}...")
    print()
    
    # Initialize all connectors
    sec_connector = SECConnector()
    yahoo_connector = YahooFinanceConnector()
    news_connector = NewsConnector(rss_feeds=["https://feeds.finance.yahoo.com/rss/2.0/headline"])
    pr_connector = PressReleaseConnector()
    
    # Gather data from all sources concurrently
    try:
        async with sec_connector, yahoo_connector, news_connector, pr_connector:
            print("📊 Gathering data from all sources...")
            
            # Run all data fetching concurrently
            results = await asyncio.gather(
                sec_connector.fetch_data(entity_id, limit=3),
                yahoo_connector.fetch_data(entity_id, data_types=['quote']),
                news_connector.fetch_data(entity_id, max_articles=3, hours_back=24),
                pr_connector.fetch_data(entity_id, max_releases=3, days_back=30),
                return_exceptions=True
            )
            
            sec_response, yahoo_response, news_response, pr_response = results
            
            # Compile comprehensive report
            print("📋 Comprehensive Company Report")
            print("-" * 40)
            
            # Basic company info from Yahoo Finance
            if isinstance(yahoo_response, Exception):
                print(f"⚠️  Yahoo Finance error: {yahoo_response}")
            elif yahoo_response.success:
                company_info = yahoo_response.data.get('company_info', {})
                current_price = yahoo_response.data.get('current_price', {})
                
                print(f"Company: {company_info.get('name', entity_id)}")
                print(f"Sector: {company_info.get('sector', 'Unknown')}")
                print(f"Current Price: ${current_price.get('price', 0):.2f}")
                print(f"Market Cap: ${current_price.get('market_cap', 0):,.0f}" if current_price.get('market_cap') else "Market Cap: N/A")
            
            # SEC filing info
            if isinstance(sec_response, Exception):
                print(f"⚠️  SEC EDGAR error: {sec_response}")
            elif sec_response.success:
                sec_data = sec_response.data
                print(f"CIK: {sec_data.get('cik', 'Unknown')}")
                print(f"Recent Filings: {len(sec_data.get('recent_filings', []))}")
                
                # Latest financial metrics
                metrics = sec_data.get('financial_metrics', {})
                if metrics:
                    print("Latest Financial Metrics:")
                    for metric, value in list(metrics.items())[:2]:
                        if value:
                            print(f"  - {metric.replace('_', ' ').title()}: ${value:,.0f}")
            
            # News sentiment
            if isinstance(news_response, Exception):
                print(f"⚠️  News error: {news_response}")
            elif news_response.success:
                news_data = news_response.data
                articles = news_data.get('articles', [])
                summary = news_data.get('summary', {})
                sentiment_dist = summary.get('sentiment_distribution', {})
                
                print(f"Recent News Articles: {len(articles)}")
                if sentiment_dist:
                    total_articles = sum(sentiment_dist.values())
                    if total_articles > 0:
                        pos_pct = (sentiment_dist.get('positive', 0) / total_articles) * 100
                        neg_pct = (sentiment_dist.get('negative', 0) / total_articles) * 100
                        print(f"News Sentiment: {pos_pct:.0f}% positive, {neg_pct:.0f}% negative")
            
            # Press releases
            if isinstance(pr_response, Exception):
                print(f"⚠️  Press Release error: {pr_response}")
            elif pr_response.success:
                pr_data = pr_response.data
                releases = pr_data.get('press_releases', [])
                summary = pr_data.get('summary', {})
                event_types = summary.get('event_types', {})
                
                print(f"Recent Press Releases: {len(releases)}")
                if event_types:
                    most_common = max(event_types.items(), key=lambda x: x[1])
                    print(f"Most Common Event Type: {most_common[0]} ({most_common[1]} releases)")
            
            print()
            print("✅ Comprehensive data gathering completed!")
            
    except Exception as e:
        print(f"💥 Comprehensive gathering failed: {e}")


async def main():
    """Run all connector demonstrations."""
    print("🚀 Data Source Connectors Demonstration")
    print("=" * 50)
    print("This demo shows all implemented connectors:")
    print("- SEC EDGAR: Financial filings and company facts")
    print("- Yahoo Finance: Stock prices and financial metrics")
    print("- News RSS: Financial news articles")
    print("- Press Releases: Company announcements")
    print()
    
    # Run individual connector demos
    await demo_sec_connector()
    await demo_yahoo_finance_connector()
    await demo_news_connector()
    await demo_press_release_connector()
    
    # Run comprehensive demo
    await demo_comprehensive_data_gathering()
    
    print("🎉 All connector demonstrations completed!")
    print()
    print("💡 Next Steps:")
    print("- Implement data processing and feature engineering")
    print("- Add NLP event processing for news analysis")
    print("- Build machine learning scoring engine")
    print("- Create explainability framework")


if __name__ == "__main__":
    asyncio.run(main())