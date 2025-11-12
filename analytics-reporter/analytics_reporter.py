#!/usr/bin/env python3
"""
Analytics Reporting Service - Step 5
Reads production logs from CSV file and generates periodic analytics reports
Uses pandas for efficient data processing
"""

import pandas as pd
import os
import time
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class AnalyticsReporter:
    """Generates manufacturing analytics reports from CSV logs using pandas"""
    
    def __init__(self, logs_path: str = "/data/logs.csv",
                 reports_path: str = "/data/reports"):
        self.logs_path = logs_path
        self.reports_path = reports_path
        self.ensure_directories()
    
    def ensure_directories(self):
        """Ensure report directory exists"""
        os.makedirs(self.reports_path, exist_ok=True)
        logger.info(f"✅ Reports directory ready: {self.reports_path}")
    
    def read_csv_logs(self, since_timestamp: datetime = None) -> pd.DataFrame:
        """
        Read production logs from CSV file into pandas DataFrame
        
        Args:
            since_timestamp: Only read events after this time (for periodic reporting)
        
        Returns:
            DataFrame with columns: order_uuid, product_uuid, part_uuid, timestamp, event_type
        """
        
        if not os.path.exists(self.logs_path):
            logger.warning(f"⚠️  CSV file not found: {self.logs_path}")
            return pd.DataFrame()
        
        try:
            # Read CSV
            df = pd.read_csv(self.logs_path)
            
            # Convert timestamp to datetime
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # Filter by time if specified
            if since_timestamp is not None:
                df = df[df['timestamp'] >= since_timestamp]
            
            logger.info(f"📖 Read {len(df)} events from CSV")
            return df
            
        except Exception as e:
            logger.error(f"❌ Error reading CSV: {e}")
            return pd.DataFrame()
    
    def calculate_analytics(self, df: pd.DataFrame) -> dict:
        """
        Calculate analytics from production events using pandas
        
        Args:
            df: DataFrame with production events
        
        Returns:
            Dict with analytics metrics
        """
        
        if df.empty:
            logger.warning("⚠️  No events to analyze")
            return {
                'total_items_produced': 0,
                'average_production_time': 0,
                'products': {}
            }
        
        try:
            # Separate start and end events
            start_events = df[df['event_type'].str.lower() == 'start'].copy()
            end_events = df[df['event_type'].str.lower() == 'end'].copy()
            
            # Merge start and end events by order, product, and part
            merged = start_events.merge(
                end_events,
                on=['order_uuid', 'product_uuid', 'part_uuid'],
                suffixes=('_start', '_end')
            )
            
            # Calculate production time for each item
            merged['production_time'] = (
                merged['timestamp_end'] - merged['timestamp_start']
            ).dt.total_seconds()
            
            # Filter out negative times (data quality)
            merged = merged[merged['production_time'] > 0]
            
            # Total items produced
            total_items = len(merged)
            
            # Overall average production time
            if total_items > 0:
                average_production_time = merged['production_time'].mean()
            else:
                average_production_time = 0
            
            # Per-product analytics
            product_analytics = {}
            for product_uuid, group in merged.groupby('product_uuid'):
                product_uuid_str = str(product_uuid)
                
                product_analytics[product_uuid_str] = {
                    'count': len(group),
                    'avg_time': round(group['production_time'].mean(), 2),
                    'min_time': round(group['production_time'].min(), 2),
                    'max_time': round(group['production_time'].max(), 2)
                }
            
            result = {
                'total_items_produced': total_items,
                'average_production_time': round(average_production_time, 2),
                'products': product_analytics
            }
            
            logger.info(f"✅ Analytics calculated: {total_items} items, "
                       f"avg time {result['average_production_time']}s")
            
            return result
            
        except Exception as e:
            logger.error(f"❌ Error calculating analytics: {e}")
            return {
                'total_items_produced': 0,
                'average_production_time': 0,
                'products': {}
            }
    
    def generate_report(self, analytics: dict, 
                       period_start: datetime,
                       period_end: datetime) -> str:
        """Generate human-readable report"""
        
        report = []
        report.append("=" * 70)
        report.append("MANUFACTURING ANALYTICS REPORT")
        report.append("=" * 70)
        report.append(f"Report Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}")
        report.append(f"Period: {period_start.strftime('%Y-%m-%d %H:%M:%S')} to {period_end.strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Key Metrics
        report.append("📊 KEY METRICS")
        report.append("-" * 70)
        report.append(f"Total Items Produced: {analytics['total_items_produced']}")
        report.append(f"Average Production Time: {analytics['average_production_time']} seconds")
        report.append("")
        
        # Product Breakdown
        if analytics['products']:
            report.append("📦 PRODUCT BREAKDOWN")
            report.append("-" * 70)
            for product_uuid in sorted(analytics['products'].keys()):
                stats = analytics['products'][product_uuid]
                report.append(f"\nProduct: {product_uuid}")
                report.append(f"  Items Produced:        {stats['count']}")
                report.append(f"  Average Time:          {stats['avg_time']} seconds")
                report.append(f"  Min Time:              {stats['min_time']} seconds")
                report.append(f"  Max Time:              {stats['max_time']} seconds")
        
        report.append("")
        report.append("=" * 70)
        
        return "\n".join(report)
    
    def save_reports(self, analytics: dict,
                     period_start: datetime,
                     period_end: datetime):
        """Save analytics to CSV files using pandas"""
        
        try:
            timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
            report_timestamp = datetime.utcnow().isoformat()
            
            # Save summary report (wide format - columns are metrics)
            summary_file = f"{self.reports_path}/analytics_summary_{timestamp}.csv"
            summary_data = {
                'report_timestamp': [report_timestamp],
                'period_start': [period_start.isoformat()],
                'period_end': [period_end.isoformat()],
                'total_items_produced': [analytics['total_items_produced']],
                'average_production_time_seconds': [analytics['average_production_time']]
            }
            pd.DataFrame(summary_data).to_csv(summary_file, index=False)
            
            # Save product breakdown (wide format)
            products_file = f"{self.reports_path}/products_{timestamp}.csv"
            products_data = []
            for product_uuid, stats in sorted(analytics['products'].items()):
                products_data.append({
                    'report_timestamp': report_timestamp,
                    'product_uuid': product_uuid,
                    'items_produced': stats['count'],
                    'avg_time_seconds': stats['avg_time'],
                    'min_time_seconds': stats['min_time'],
                    'max_time_seconds': stats['max_time']
                })
            pd.DataFrame(products_data).to_csv(products_file, index=False)
            
            logger.info(f"✅ Reports saved to {self.reports_path}/")
            logger.info(f"   - {summary_file}")
            logger.info(f"   - {products_file}")
            
        except Exception as e:
            logger.error(f"❌ Error saving reports: {e}")
    
    def run_periodic_reporting(self, interval_minutes: int = 5):
        """Run analytics reporting continuously at specified interval"""
        
        logger.info(f"🚀 Starting periodic reporting (every {interval_minutes} minutes)")
        
        while True:
            try:
                period_end = datetime.utcnow()
                period_start = period_end - timedelta(minutes=interval_minutes)
                
                # Read events from CSV
                df = self.read_csv_logs(since_timestamp=period_start)
                
                # Calculate analytics using pandas
                analytics = self.calculate_analytics(df)
                
                # Save reports to CSV using pandas
                self.save_reports(analytics, period_start, period_end)
                
                # Print report
                report = self.generate_report(analytics, period_start, period_end)
                logger.info("\n" + report)
                
            except Exception as e:
                logger.error(f"❌ Error in reporting cycle: {e}")
            
            # Wait for next cycle
            logger.info(f"⏳ Next report in {interval_minutes} minutes...")
            time.sleep(interval_minutes * 60)


def main():
    """Main entry point"""
    
    logs_path = os.getenv('LOGS_PATH', '/data/logs.csv')
    reports_path = os.getenv('REPORTS_PATH', '/data/reports')
    reporting_interval = int(os.getenv('REPORTING_INTERVAL_MINUTES', '5'))
    
    reporter = AnalyticsReporter(logs_path=logs_path, reports_path=reports_path)
    reporter.run_periodic_reporting(interval_minutes=reporting_interval)


if __name__ == "__main__":
    main()