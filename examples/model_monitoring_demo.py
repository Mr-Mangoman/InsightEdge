"""
Demo script for ModelMonitor with Kaggle API accuracy tracking and data synchronization.

This script demonstrates the new monitoring and data sync capabilities added to the
credit intelligence platform.
"""

import asyncio
import json
from datetime import datetime, timedelta
from pathlib import Path

from src.scoring.performance_monitor import ModelMonitor


async def main():
    """Demonstrate ModelMonitor functionality."""
    
    print("🔍 Credit Intelligence Platform - Model Monitoring Demo")
    print("=" * 60)
    
    # Initialize ModelMonitor with Kaggle configuration
    kaggle_config = {
        'username': 'demo_user',
        'api_key': 'demo_key_12345',
        'dataset_name': 'credit-intelligence-demo-data'
    }
    
    monitor = ModelMonitor(
        storage_path="demo_performance_data",
        kaggle_config=kaggle_config
    )
    
    print("\n📊 1. Simulating Model Predictions and Accuracy Tracking")
    print("-" * 50)
    
    # Simulate a week of model predictions with varying accuracy
    entities = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN", "META", "NVDA"]
    
    for day in range(7):
        print(f"Day {day + 1}: Simulating predictions...")
        
        for entity in entities:
            for prediction in range(6):  # 6 predictions per day per entity
                # Simulate accuracy degradation over the week
                accuracy_factor = 1.0 - (day * 0.05)  # 5% degradation per day
                
                kaggle_score = 75 + (prediction * 2)
                local_score = int(kaggle_score * accuracy_factor)
                
                # Record performance metrics
                monitor.record_prediction_performance(
                    entity_id=entity,
                    kaggle_available=True,
                    local_available=True,
                    kaggle_score=kaggle_score,
                    local_score=local_score,
                    kaggle_confidence=0.85 - (day * 0.02),
                    local_confidence=0.80 - (day * 0.02),
                    kaggle_response_time=120.0 + (day * 10),
                    local_response_time=60.0 + (day * 5)
                )
                
                # Record accuracy metrics
                monitor.record_kaggle_accuracy(
                    entity_id=entity,
                    kaggle_score=kaggle_score,
                    local_score=local_score,
                    kaggle_confidence=0.85 - (day * 0.02),
                    response_time_ms=120.0 + (day * 10),
                    feature_count=25 + (prediction % 5)
                )
    
    print(f"✅ Recorded {len(monitor.accuracy_metrics)} accuracy metrics")
    print(f"✅ Recorded {len(monitor.recent_metrics)} performance metrics")
    
    print("\n📈 2. Analyzing Kaggle API Accuracy")
    print("-" * 40)
    
    # Calculate accuracy metrics
    accuracy_24h = monitor.get_kaggle_accuracy_rate(hours_back=24)
    accuracy_7d = monitor.get_kaggle_accuracy_rate(hours_back=168)
    
    print(f"Kaggle API Accuracy (24h): {accuracy_24h:.2%}")
    print(f"Kaggle API Accuracy (7d):  {accuracy_7d:.2%}")
    
    # Get accuracy trend
    trend = monitor.get_accuracy_trend(hours_back=168)
    daily_averages = []
    
    for day in range(7):
        day_start = day * 24
        day_end = (day + 1) * 24
        day_trend = trend[day_start:day_end]
        daily_avg = sum(day_trend) / len(day_trend) if day_trend else 0
        daily_averages.append(daily_avg)
        print(f"Day {day + 1} Average Accuracy: {daily_avg:.2%}")
    
    print("\n📤 3. Exporting Training Data")
    print("-" * 35)
    
    # Export training data for Kaggle retraining
    export_path = monitor.export_training_data(days_back=7)
    print(f"✅ Exported training data to: {export_path}")
    
    # Check export file size
    if Path(export_path).exists():
        with open(export_path, 'r') as f:
            lines = f.readlines()
            print(f"📋 Export contains {len(lines) - 1} training records")
        
        # Show metadata
        metadata_path = Path(export_path).with_suffix('.json')
        if metadata_path.exists():
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
                print(f"🏷️  Features: {len(metadata['feature_columns'])} columns")
                print(f"🎯 Target: {metadata['target_column']}")
    
    print("\n☁️  4. Simulating Kaggle Dataset Upload")
    print("-" * 40)
    
    # Upload to Kaggle (simulated)
    sync_status = await monitor.upload_to_kaggle_dataset(
        export_path, 
        "Credit Intelligence Demo Dataset"
    )
    
    print(f"📤 Upload Status: {sync_status.upload_status}")
    print(f"📊 Records Uploaded: {sync_status.records_exported}")
    print(f"⏱️  Upload Duration: {sync_status.sync_duration_seconds:.2f}s")
    print(f"🏷️  Dataset Version: {sync_status.kaggle_dataset_version}")
    
    if sync_status.error_message:
        print(f"❌ Error: {sync_status.error_message}")
    
    print("\n🤖 5. Testing Automated Sync Scheduling")
    print("-" * 42)
    
    # Test automated sync
    auto_sync_result = await monitor.schedule_automated_sync(force_sync=False)
    
    if auto_sync_result:
        print("✅ Automated sync triggered")
        print(f"   Status: {auto_sync_result.upload_status}")
    else:
        print("ℹ️  Automated sync not needed (recent sync exists)")
    
    # Get sync status summary
    sync_summary = monitor.get_sync_status_summary()
    print(f"\n📋 Sync Summary:")
    print(f"   Total Syncs: {sync_summary['total_syncs']}")
    print(f"   Successful: {sync_summary['successful_syncs']}")
    print(f"   Failed: {sync_summary['failed_syncs']}")
    print(f"   Hours Since Last: {sync_summary['hours_since_last_sync']:.1f}")
    
    print("\n📊 6. Generating Comprehensive Performance Report")
    print("-" * 52)
    
    # Generate comprehensive report
    report = monitor.generate_comparison_report(hours_back=168)
    
    print(f"📈 Report ID: {report.report_id}")
    print(f"⏰ Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"📅 Period: {report.time_period[0].strftime('%Y-%m-%d')} to {report.time_period[1].strftime('%Y-%m-%d')}")
    
    print(f"\n🎯 Model Performance:")
    print(f"   Kaggle Availability: {report.kaggle_availability:.2%}")
    print(f"   Local Availability:  {report.local_availability:.2%}")
    print(f"   Kaggle Accuracy:     {report.kaggle_accuracy_rate:.2%}")
    print(f"   Model Agreement:     {report.model_agreement_rate:.2%}")
    print(f"   Avg Score Diff:      {report.average_score_difference:.1f}")
    
    print(f"\n⚡ Response Times:")
    print(f"   Kaggle Avg: {report.kaggle_avg_response_time:.0f}ms")
    print(f"   Local Avg:  {report.local_avg_response_time:.0f}ms")
    
    print(f"\n🔍 Data Quality:")
    print(f"   Total Predictions:     {report.total_predictions}")
    print(f"   Successful Predictions: {report.successful_predictions}")
    print(f"   Failed Predictions:     {report.failed_predictions}")
    
    if report.last_data_sync:
        print(f"\n☁️  Last Data Sync:")
        print(f"   Timestamp: {report.last_data_sync.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   Status: {report.last_data_sync.upload_status}")
        print(f"   Records: {report.last_data_sync.records_exported}")
    
    print(f"\n💡 Recommendations ({len(report.performance_recommendations)}):")
    for i, rec in enumerate(report.performance_recommendations[:3], 1):
        print(f"   {i}. {rec}")
    
    print(f"\n⚙️  Configuration Suggestions ({len(report.configuration_suggestions)}):")
    for i, sug in enumerate(report.configuration_suggestions[:3], 1):
        print(f"   {i}. {sug}")
    
    print("\n📁 7. Exporting Report")
    print("-" * 25)
    
    # Export report to JSON
    report_path = monitor.export_report_to_json(report)
    print(f"✅ Report exported to: {report_path}")
    
    print("\n🔄 8. Testing Real-time Metrics")
    print("-" * 35)
    
    # Get real-time metrics
    real_time_metrics = monitor.get_real_time_metrics()
    
    print(f"Status: {real_time_metrics['status']}")
    if real_time_metrics['status'] == 'active':
        metrics = real_time_metrics['metrics']
        print(f"Kaggle Availability: {metrics['kaggle_availability_rate']:.2%}")
        print(f"Local Availability:  {metrics['local_availability_rate']:.2%}")
        print(f"Predictions (1h):    {metrics['total_predictions_last_hour']}")
        print(f"Metrics Collected:   {metrics['metrics_collected']}")
    
    print("\n✨ Demo Complete!")
    print("=" * 60)
    print("The ModelMonitor now provides:")
    print("• Kaggle API accuracy tracking")
    print("• Automated training data export")
    print("• Kaggle dataset synchronization")
    print("• Enhanced performance reporting")
    print("• Real-time monitoring capabilities")
    print("• Automated sync scheduling")


if __name__ == "__main__":
    asyncio.run(main())