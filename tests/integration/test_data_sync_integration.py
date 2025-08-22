"""
Integration tests for data synchronization between ModelMonitor and Kaggle.
"""

import pytest
import asyncio
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

from src.scoring.performance_monitor import ModelMonitor, MetricType
from src.scoring.ensemble_model import EnsembleModelService, EnsembleConfig
from src.scoring.kaggle_service import KaggleModelConfig
from src.scoring.local_model import LocalModelConfig


@pytest.fixture
def temp_storage():
    """Create temporary storage directory for tests."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def kaggle_config():
    """Sample Kaggle configuration for integration tests."""
    return {
        'username': 'integration_test_user',
        'api_key': 'test_integration_key_456',
        'dataset_name': 'credit-intelligence-integration-test'
    }


@pytest.fixture
def model_monitor(temp_storage, kaggle_config):
    """Create ModelMonitor instance for integration testing."""
    return ModelMonitor(
        storage_path=temp_storage,
        kaggle_config=kaggle_config
    )


class TestDataSyncIntegration:
    """Integration tests for data synchronization workflow."""
    
    @pytest.mark.asyncio
    async def test_end_to_end_data_sync_workflow(self, model_monitor):
        """Test complete data sync workflow from metrics to Kaggle upload."""
        
        # Step 1: Simulate model predictions and accuracy tracking
        entities = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN"]
        
        for day in range(7):  # 7 days of data
            for entity in entities:
                for hour in range(0, 24, 4):  # Every 4 hours
                    timestamp = datetime.now() - timedelta(days=day, hours=hour)
                    
                    # Simulate varying accuracy over time
                    base_score = 70 + (day * 2)  # Improving over time
                    kaggle_score = base_score + (hour % 3)  # Some hourly variation
                    local_score = base_score + ((hour + 1) % 3)  # Slightly different variation
                    
                    # Record performance metrics
                    model_monitor.record_prediction_performance(
                        entity_id=entity,
                        kaggle_available=True,
                        local_available=True,
                        kaggle_score=kaggle_score,
                        local_score=local_score,
                        kaggle_confidence=0.8 + (day * 0.02),
                        local_confidence=0.75 + (day * 0.02),
                        kaggle_response_time=100.0 + (hour * 5),
                        local_response_time=50.0 + (hour * 2)
                    )
                    
                    # Record accuracy metrics
                    model_monitor.record_kaggle_accuracy(
                        entity_id=entity,
                        kaggle_score=kaggle_score,
                        local_score=local_score,
                        kaggle_confidence=0.8 + (day * 0.02),
                        response_time_ms=100.0 + (hour * 5),
                        feature_count=25 + (day % 5)
                    )
        
        # Step 2: Check accuracy rate calculation
        accuracy_rate = model_monitor.get_kaggle_accuracy_rate(hours_back=168)  # 7 days
        assert 0.0 <= accuracy_rate <= 1.0
        
        # Step 3: Export training data
        export_path = model_monitor.export_training_data(days_back=7)
        
        # Verify export file exists and has content
        assert Path(export_path).exists()
        
        with open(export_path, 'r') as f:
            lines = f.readlines()
            assert len(lines) > 1  # Header + data rows
            
        # Verify metadata file
        metadata_path = Path(export_path).with_suffix('.json')
        assert metadata_path.exists()
        
        # Step 4: Mock Kaggle upload and test sync
        with patch.object(model_monitor, '_upload_to_kaggle_api', new_callable=AsyncMock) as mock_upload:
            mock_upload.return_value = {
                'status': 'success',
                'version': 'v_integration_test',
                'url': 'https://kaggle.com/integration-test'
            }
            
            sync_status = await model_monitor.upload_to_kaggle_dataset(export_path)
        
        # Verify sync completed successfully
        assert sync_status.upload_status == 'success'
        assert sync_status.kaggle_dataset_version == 'v_integration_test'
        assert sync_status.records_exported > 0
        
        # Step 5: Verify sync history and status
        sync_summary = model_monitor.get_sync_status_summary()
        assert sync_summary['status'] == 'active'
        assert sync_summary['successful_syncs'] == 1
        assert sync_summary['failed_syncs'] == 0
        
        # Step 6: Generate comprehensive report
        report = model_monitor.generate_comparison_report(hours_back=168)
        
        # Verify report includes all new metrics
        assert hasattr(report, 'kaggle_accuracy_rate')
        assert hasattr(report, 'accuracy_trend')
        assert hasattr(report, 'last_data_sync')
        assert report.last_data_sync is not None
        assert report.last_data_sync.upload_status == 'success'
    
    @pytest.mark.asyncio
    async def test_automated_sync_trigger_conditions(self, model_monitor):
        """Test various conditions that should trigger automated sync."""
        
        # Test 1: Low accuracy should trigger sync
        for i in range(60):
            model_monitor.record_kaggle_accuracy(
                entity_id=f"LOW_ACC_{i}",
                kaggle_score=70,
                local_score=50,  # Poor accuracy (20 point difference)
                kaggle_confidence=0.6,
                response_time_ms=100.0,
                feature_count=20
            )
        
        with patch.object(model_monitor, 'upload_to_kaggle_dataset', new_callable=AsyncMock) as mock_upload:
            mock_upload.return_value = Mock(upload_status='success')
            
            sync_result = await model_monitor.schedule_automated_sync()
            
        assert sync_result is not None
        mock_upload.assert_called_once()
        
        # Test 2: Recent sync should prevent new sync
        model_monitor.sync_history.clear()
        recent_sync = Mock()
        recent_sync.timestamp = datetime.now() - timedelta(hours=1)
        model_monitor.sync_history.append(recent_sync)
        
        sync_result = await model_monitor.schedule_automated_sync()
        assert sync_result is None  # Should not sync again
    
    @pytest.mark.asyncio
    async def test_sync_failure_handling(self, model_monitor):
        """Test handling of sync failures and error recovery."""
        
        # Add some accuracy metrics
        for i in range(20):
            model_monitor.record_kaggle_accuracy(
                entity_id=f"FAIL_TEST_{i}",
                kaggle_score=75,
                local_score=45,  # Poor accuracy to trigger sync
                kaggle_confidence=0.7,
                response_time_ms=120.0,
                feature_count=22
            )
        
        # Mock upload failure
        with patch.object(model_monitor, '_upload_to_kaggle_api', new_callable=AsyncMock) as mock_upload:
            mock_upload.side_effect = Exception("Network timeout")
            
            sync_status = await model_monitor.schedule_automated_sync(force_sync=True)
        
        # Verify failure was handled gracefully
        assert sync_status is not None
        assert sync_status.upload_status == 'failed'
        assert 'Network timeout' in sync_status.error_message
        
        # Verify failure is recorded in history
        assert len(model_monitor.sync_history) == 1
        assert model_monitor.sync_history[0].upload_status == 'failed'
        
        # Verify sync summary reflects failure
        summary = model_monitor.get_sync_status_summary()
        assert summary['failed_syncs'] == 1
        assert summary['successful_syncs'] == 0
    
    def test_accuracy_trend_analysis(self, model_monitor):
        """Test accuracy trend analysis over extended periods."""
        
        # Simulate accuracy degradation over time
        base_time = datetime.now() - timedelta(days=7)
        
        for day in range(7):
            for hour in range(24):
                timestamp = base_time + timedelta(days=day, hours=hour)
                
                # Simulate degrading accuracy over time
                accuracy_factor = 1.0 - (day * 0.1)  # Gets worse each day
                
                kaggle_score = 75
                local_score = int(75 * accuracy_factor)  # Local score degrades
                
                with patch('src.scoring.performance_monitor.datetime') as mock_datetime:
                    mock_datetime.now.return_value = timestamp
                    
                    model_monitor.record_kaggle_accuracy(
                        entity_id=f"TREND_TEST_{hour}",
                        kaggle_score=kaggle_score,
                        local_score=local_score,
                        kaggle_confidence=0.8,
                        response_time_ms=100.0,
                        feature_count=25
                    )
        
        # Analyze trend
        trend = model_monitor.get_accuracy_trend(hours_back=168)  # 7 days
        
        # Verify trend shows degradation
        assert len(trend) == 168  # One value per hour
        
        # Early hours should have better accuracy than later hours
        early_accuracy = sum(trend[:24]) / 24  # First day average
        late_accuracy = sum(trend[-24:]) / 24  # Last day average
        
        assert early_accuracy > late_accuracy
    
    @pytest.mark.asyncio
    async def test_concurrent_sync_operations(self, model_monitor):
        """Test handling of concurrent sync operations."""
        
        # Add accuracy metrics
        for i in range(30):
            model_monitor.record_kaggle_accuracy(
                entity_id=f"CONCURRENT_{i}",
                kaggle_score=70,
                local_score=50,
                kaggle_confidence=0.7,
                response_time_ms=100.0,
                feature_count=20
            )
        
        # Mock slow upload
        async def slow_upload(*args, **kwargs):
            await asyncio.sleep(0.1)  # Simulate slow upload
            return Mock(upload_status='success', sync_id=f'sync_{len(args)}')
        
        with patch.object(model_monitor, 'upload_to_kaggle_dataset', side_effect=slow_upload):
            # Start multiple sync operations
            tasks = [
                model_monitor.schedule_automated_sync(force_sync=True),
                model_monitor.schedule_automated_sync(force_sync=True),
                model_monitor.schedule_automated_sync(force_sync=True)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verify all operations completed (some may be None if sync wasn't needed)
        successful_syncs = [r for r in results if r is not None and not isinstance(r, Exception)]
        assert len(successful_syncs) >= 1  # At least one should succeed
    
    def test_feature_extraction_integration(self, model_monitor):
        """Test feature extraction from real performance metrics."""
        
        # Add comprehensive performance metrics
        entity_id = "FEATURE_TEST"
        
        # Add various metric types
        metric_types_and_values = [
            (MetricType.CONFIDENCE, 0.85),
            (MetricType.RESPONSE_TIME, 150.0),
            (MetricType.AVAILABILITY, 1.0),
            (MetricType.AGREEMENT, 0.9),
            (MetricType.SCORE_VARIANCE, 5.0)
        ]
        
        for metric_type, value in metric_types_and_values:
            for i in range(3):  # Multiple samples per type
                model_monitor._add_metric(
                    metric_type, 
                    value + (i * 0.1), 
                    datetime.now(), 
                    entity_id, 
                    "kaggle"
                )
        
        # Extract features
        metrics = [m for m in model_monitor.recent_metrics if m.entity_id == entity_id]
        features = model_monitor._extract_features_from_metrics(metrics)
        
        # Verify all metric types were converted to features
        expected_features = [
            'confidence_avg', 'confidence_std',
            'response_time_avg', 'response_time_std',
            'availability_avg', 'availability_std',
            'agreement_avg', 'agreement_std',
            'score_variance_avg', 'score_variance_std'
        ]
        
        for feature in expected_features:
            assert feature in features
            assert isinstance(features[feature], (int, float))
    
    @pytest.mark.asyncio
    async def test_kaggle_package_creation_integration(self, model_monitor):
        """Test complete Kaggle package creation workflow."""
        
        # Create realistic training data export
        training_data = []
        for i in range(100):
            training_data.append({
                'entity_id': f'STOCK_{i % 10}',
                'timestamp': (datetime.now() - timedelta(hours=i)).isoformat(),
                'target_score': 70 + (i % 30),
                'confidence': 0.7 + (i % 3) * 0.1,
                'confidence_avg': 0.8 + (i % 5) * 0.02,
                'response_time_avg': 100 + (i % 10) * 10,
                'availability_avg': 0.95 + (i % 2) * 0.05
            })
        
        # Export to CSV
        import pandas as pd
        df = pd.DataFrame(training_data)
        export_path = model_monitor.storage_path / "integration_test_export.csv"
        df.to_csv(export_path, index=False)
        
        # Create Kaggle package
        package_path = await model_monitor._create_kaggle_dataset_package(
            str(export_path),
            "Integration Test Dataset"
        )
        
        # Verify package structure
        assert Path(package_path).exists()
        
        import zipfile
        with zipfile.ZipFile(package_path, 'r') as zipf:
            files = zipf.namelist()
            
            # Verify required files
            assert 'integration_test_export.csv' in files
            assert 'dataset-metadata.json' in files
            
            # Verify metadata content
            metadata_content = zipf.read('dataset-metadata.json')
            import json
            metadata = json.loads(metadata_content)
            
            assert metadata['title'] == "Integration Test Dataset"
            assert 'resources' in metadata
            assert len(metadata['resources']) == 1
            assert metadata['resources'][0]['path'] == 'integration_test_export.csv'
    
    def test_performance_monitoring_integration(self, model_monitor):
        """Test integration between performance monitoring and accuracy tracking."""
        
        # Record coordinated performance and accuracy metrics
        entities = ["INTEG_1", "INTEG_2", "INTEG_3"]
        
        for entity in entities:
            for i in range(10):
                # Record performance first
                model_monitor.record_prediction_performance(
                    entity_id=entity,
                    kaggle_available=True,
                    local_available=True,
                    kaggle_score=75 + i,
                    local_score=73 + i,
                    kaggle_confidence=0.8 + (i * 0.01),
                    local_confidence=0.75 + (i * 0.01),
                    kaggle_response_time=100.0 + (i * 5),
                    local_response_time=50.0 + (i * 2)
                )
        
        # Generate comprehensive report
        report = model_monitor.generate_comparison_report(hours_back=1)
        
        # Verify integration between different metric types
        assert report.total_predictions > 0
        assert report.kaggle_availability > 0
        assert report.local_availability > 0
        assert report.kaggle_accuracy_rate >= 0
        
        # Verify recommendations consider both performance and accuracy
        recommendations = report.performance_recommendations
        assert len(recommendations) > 0
        
        # Should have recommendations about both performance and accuracy
        has_performance_rec = any('response time' in rec.lower() or 'availability' in rec.lower() 
                                for rec in recommendations)
        has_accuracy_rec = any('accuracy' in rec.lower() or 'agreement' in rec.lower() 
                             for rec in recommendations)
        
        # At least one type of recommendation should be present
        assert has_performance_rec or has_accuracy_rec or 'acceptable thresholds' in recommendations[0]


if __name__ == "__main__":
    pytest.main([__file__])