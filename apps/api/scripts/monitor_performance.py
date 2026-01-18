#!/usr/bin/env python3
"""
Performance monitoring script for NiceHouse RD API.
Monitors database, cache, WebSocket, and CDN performance metrics.
"""

import asyncio
import logging
import sys
import time
import json
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import argparse

# Redis removed
import aiohttp
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import text

# Add the parent directory to the path so we can import from app
sys.path.append('..')

from app.config import get_settings
from app.services.performance_optimization_service import performance_service
from app.services.cdn_optimization_service import cdn_service
from app.services.websocket_optimization_service import websocket_optimization_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


class PerformanceMonitor:
    """Comprehensive performance monitoring system."""
    
    def __init__(self):
        self.engine = create_async_engine(
            settings.DATABASE_URL,
            echo=False,
            pool_size=5,
            max_overflow=10
        )
        self.session_factory = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )
        self.redis_client: Optional[object] = None
        self.http_session: Optional[aiohttp.ClientSession] = None
        
        # Performance thresholds
        self.thresholds = {
            'database': {
                'cache_hit_ratio_min': 95.0,
                'index_usage_ratio_min': 80.0,
                'avg_query_time_max': 100.0,  # ms
                'active_connections_max': 50,
                'bloat_ratio_max': 20.0
            },
            'cache': {
                'hit_rate_min': 80.0,
                'memory_usage_max': 80.0,  # percentage
                'response_time_max': 5.0   # ms
            },
            'websocket': {
                'connection_count_max': 8000,
                'message_queue_size_max': 1000,
                'error_rate_max': 5.0,     # percentage
                'avg_response_time_max': 50.0  # ms
            },
            'api': {
                'response_time_p95_max': 500.0,  # ms
                'error_rate_max': 1.0,          # percentage
                'throughput_min': 100.0         # requests/minute
            }
        }
    
    async def initialize(self):
        """Initialize monitoring connections."""
        
        try:
            # Initialize HTTP session
            self.http_session = aiohttp.ClientSession(
                timeout=aiohttp.ClientTimeout(total=10)
            )
            
            # Initialize services
            await performance_service.initialize_redis()
            await cdn_service.initialize_aws_clients()
            
            logger.info("Performance monitor initialized")
            
        except Exception as e:
            logger.error(f"Failed to initialize performance monitor: {e}")
            raise
    
    async def monitor_database_performance(self) -> Dict[str, Any]:
        """Monitor database performance metrics."""
        
        logger.info("Monitoring database performance...")
        
        async with self.session_factory() as session:
            try:
                # Query performance metrics
                query_stats = await session.execute(text("""
                    SELECT 
                        count(*) as total_queries,
                        avg(mean_time) as avg_query_time,
                        max(mean_time) as max_query_time,
                        sum(calls) as total_calls,
                        sum(total_time) as total_time
                    FROM pg_stat_statements
                    WHERE query NOT LIKE '%pg_stat_statements%'
                """))
                
                query_data = query_stats.first()
                
                # Connection statistics
                conn_stats = await session.execute(text("""
                    SELECT 
                        count(*) as total_connections,
                        count(*) FILTER (WHERE state = 'active') as active_connections,
                        count(*) FILTER (WHERE state = 'idle') as idle_connections,
                        count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction,
                        count(*) FILTER (WHERE wait_event IS NOT NULL) as waiting_connections
                    FROM pg_stat_activity
                    WHERE datname = current_database()
                """))
                
                conn_data = conn_stats.first()
                
                # Cache hit ratio
                cache_hit = await session.execute(text("""
                    SELECT 
                        sum(heap_blks_hit) / nullif(sum(heap_blks_hit) + sum(heap_blks_read), 0) * 100 as cache_hit_ratio
                    FROM pg_statio_user_tables
                """))
                
                cache_hit_ratio = cache_hit.scalar() or 0
                
                # Index usage ratio
                index_usage = await session.execute(text("""
                    SELECT 
                        100 * sum(idx_tup_fetch) / nullif(sum(seq_tup_read) + sum(idx_tup_fetch), 0) as index_usage_ratio
                    FROM pg_stat_user_tables
                    WHERE seq_tup_read + idx_tup_fetch > 0
                """))
                
                index_usage_ratio = index_usage.scalar() or 0
                
                # Table bloat
                bloat_stats = await session.execute(text("""
                    SELECT 
                        tablename,
                        n_live_tup,
                        n_dead_tup,
                        CASE 
                            WHEN n_live_tup > 0 
                            THEN (n_dead_tup::float / n_live_tup::float) * 100
                            ELSE 0 
                        END as bloat_ratio
                    FROM pg_stat_user_tables
                    WHERE n_live_tup > 100
                    ORDER BY bloat_ratio DESC
                    LIMIT 5
                """))
                
                bloat_data = [
                    {
                        'table': row.tablename,
                        'live_tuples': row.n_live_tup,
                        'dead_tuples': row.n_dead_tup,
                        'bloat_ratio': round(row.bloat_ratio, 2)
                    }
                    for row in bloat_stats
                ]
                
                # Database size
                db_size = await session.execute(text("""
                    SELECT pg_database_size(current_database()) as size_bytes
                """))
                
                size_bytes = db_size.scalar()
                
                # Performance alerts
                alerts = []
                
                if cache_hit_ratio < self.thresholds['database']['cache_hit_ratio_min']:
                    alerts.append(f"Low cache hit ratio: {cache_hit_ratio:.1f}%")
                
                if index_usage_ratio < self.thresholds['database']['index_usage_ratio_min']:
                    alerts.append(f"Low index usage ratio: {index_usage_ratio:.1f}%")
                
                if query_data.avg_query_time and query_data.avg_query_time > self.thresholds['database']['avg_query_time_max']:
                    alerts.append(f"High average query time: {query_data.avg_query_time:.1f}ms")
                
                if conn_data.active_connections > self.thresholds['database']['active_connections_max']:
                    alerts.append(f"High active connections: {conn_data.active_connections}")
                
                for bloat in bloat_data:
                    if bloat['bloat_ratio'] > self.thresholds['database']['bloat_ratio_max']:
                        alerts.append(f"High bloat in {bloat['table']}: {bloat['bloat_ratio']}%")
                
                return {
                    'timestamp': datetime.utcnow().isoformat(),
                    'query_performance': {
                        'total_queries': query_data.total_queries or 0,
                        'avg_query_time_ms': round(query_data.avg_query_time or 0, 2),
                        'max_query_time_ms': round(query_data.max_query_time or 0, 2),
                        'total_calls': query_data.total_calls or 0,
                        'total_time_ms': round(query_data.total_time or 0, 2)
                    },
                    'connections': {
                        'total': conn_data.total_connections,
                        'active': conn_data.active_connections,
                        'idle': conn_data.idle_connections,
                        'idle_in_transaction': conn_data.idle_in_transaction,
                        'waiting': conn_data.waiting_connections
                    },
                    'cache_performance': {
                        'hit_ratio_percent': round(cache_hit_ratio, 2),
                        'index_usage_percent': round(index_usage_ratio, 2)
                    },
                    'storage': {
                        'database_size_bytes': size_bytes,
                        'database_size_mb': round(size_bytes / 1024 / 1024, 2)
                    },
                    'table_bloat': bloat_data,
                    'alerts': alerts,
                    'status': 'healthy' if not alerts else 'warning'
                }
                
            except Exception as e:
                logger.error(f"Database monitoring error: {e}")
                return {
                    'timestamp': datetime.utcnow().isoformat(),
                    'error': str(e),
                    'status': 'error'
                }
    
    async def monitor_cache_performance(self) -> Dict[str, Any]:
        """Monitor cache performance (Redis removed)."""
        
        logger.info("Monitoring cache performance...")
        
        try:
            # Provide placeholder metrics now that Redis is removed
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'hit_rate_percent': 0.0,
                'memory': {
                    'used_bytes': 0,
                    'used_mb': 0.0,
                    'max_bytes': 0,
                    'usage_percent': 0.0
                },
                'performance': {
                    'response_time_ms': 0.0,
                    'keyspace_hits': 0,
                    'keyspace_misses': 0,
                    'total_requests': 0
                },
                'connections': {
                    'connected_clients': 0,
                    'blocked_clients': 0
                },
                'alerts': ['Cache backend removed'],
                'status': 'warning'
            }
            
        except Exception as e:
            logger.error(f"Cache monitoring error: {e}")
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e),
                'status': 'error'
            }
    
    async def monitor_websocket_performance(self) -> Dict[str, Any]:
        """Monitor WebSocket performance."""
        
        logger.info("Monitoring WebSocket performance...")
        
        try:
            # Get WebSocket stats from optimization service
            ws_stats = websocket_optimization_service.get_performance_stats()
            
            # Extract key metrics
            connections = ws_stats.get('connections', {})
            performance = ws_stats.get('performance', {})
            message_queues = ws_stats.get('message_queues', {})
            
            # Calculate derived metrics
            connection_count = connections.get('active_connections', 0)
            error_rate = 0
            
            if performance.get('messages_sent', 0) > 0:
                error_rate = (performance.get('errors', 0) / performance.get('messages_sent', 1)) * 100
            
            # Performance alerts
            alerts = []
            
            if connection_count > self.thresholds['websocket']['connection_count_max']:
                alerts.append(f"High connection count: {connection_count}")
            
            if error_rate > self.thresholds['websocket']['error_rate_max']:
                alerts.append(f"High error rate: {error_rate:.1f}%")
            
            total_queued = message_queues.get('total_queued_messages', 0)
            if total_queued > self.thresholds['websocket']['message_queue_size_max']:
                alerts.append(f"High message queue size: {total_queued}")
            
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'connections': connections,
                'performance': {
                    **performance,
                    'error_rate_percent': round(error_rate, 2)
                },
                'message_queues': message_queues,
                'alerts': alerts,
                'status': 'healthy' if not alerts else 'warning'
            }
            
        except Exception as e:
            logger.error(f"WebSocket monitoring error: {e}")
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e),
                'status': 'error'
            }
    
    async def monitor_api_performance(self) -> Dict[str, Any]:
        """Monitor API endpoint performance."""
        
        logger.info("Monitoring API performance...")
        
        try:
            if not self.http_session:
                return {
                    'timestamp': datetime.utcnow().isoformat(),
                    'error': 'HTTP session not available',
                    'status': 'error'
                }
            
            # Test key endpoints
            endpoints = [
                {'path': '/health', 'name': 'health_check'},
                {'path': '/api/v1/properties', 'name': 'properties_list'},
                {'path': '/api/v1/performance/health', 'name': 'performance_health'}
            ]
            
            endpoint_results = []
            total_response_time = 0
            successful_requests = 0
            failed_requests = 0
            
            base_url = f"http://localhost:{settings.port}"
            
            for endpoint in endpoints:
                try:
                    start_time = time.time()
                    
                    async with self.http_session.get(
                        f"{base_url}{endpoint['path']}"
                    ) as response:
                        response_time = (time.time() - start_time) * 1000
                        
                        endpoint_results.append({
                            'name': endpoint['name'],
                            'path': endpoint['path'],
                            'status_code': response.status,
                            'response_time_ms': round(response_time, 2),
                            'success': 200 <= response.status < 300
                        })
                        
                        total_response_time += response_time
                        
                        if 200 <= response.status < 300:
                            successful_requests += 1
                        else:
                            failed_requests += 1
                
                except Exception as e:
                    endpoint_results.append({
                        'name': endpoint['name'],
                        'path': endpoint['path'],
                        'error': str(e),
                        'success': False
                    })
                    failed_requests += 1
            
            # Calculate metrics
            total_requests = successful_requests + failed_requests
            avg_response_time = total_response_time / len(endpoints) if endpoints else 0
            error_rate = (failed_requests / total_requests * 100) if total_requests > 0 else 0
            
            # Performance alerts
            alerts = []
            
            if avg_response_time > self.thresholds['api']['response_time_p95_max']:
                alerts.append(f"High average response time: {avg_response_time:.1f}ms")
            
            if error_rate > self.thresholds['api']['error_rate_max']:
                alerts.append(f"High error rate: {error_rate:.1f}%")
            
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'endpoints': endpoint_results,
                'summary': {
                    'total_requests': total_requests,
                    'successful_requests': successful_requests,
                    'failed_requests': failed_requests,
                    'avg_response_time_ms': round(avg_response_time, 2),
                    'error_rate_percent': round(error_rate, 2)
                },
                'alerts': alerts,
                'status': 'healthy' if not alerts else 'warning'
            }
            
        except Exception as e:
            logger.error(f"API monitoring error: {e}")
            return {
                'timestamp': datetime.utcnow().isoformat(),
                'error': str(e),
                'status': 'error'
            }
    
    async def generate_performance_report(self) -> Dict[str, Any]:
        """Generate comprehensive performance report."""
        
        logger.info("Generating performance report...")
        
        # Collect all metrics
        database_metrics = await self.monitor_database_performance()
        cache_metrics = await self.monitor_cache_performance()
        websocket_metrics = await self.monitor_websocket_performance()
        api_metrics = await self.monitor_api_performance()
        
        # Aggregate alerts
        all_alerts = []
        all_alerts.extend(database_metrics.get('alerts', []))
        all_alerts.extend(cache_metrics.get('alerts', []))
        all_alerts.extend(websocket_metrics.get('alerts', []))
        all_alerts.extend(api_metrics.get('alerts', []))
        
        # Determine overall status
        statuses = [
            database_metrics.get('status', 'unknown'),
            cache_metrics.get('status', 'unknown'),
            websocket_metrics.get('status', 'unknown'),
            api_metrics.get('status', 'unknown')
        ]
        
        if 'error' in statuses:
            overall_status = 'error'
        elif 'warning' in statuses:
            overall_status = 'warning'
        else:
            overall_status = 'healthy'
        
        # Calculate performance score
        performance_score = self._calculate_performance_score(
            database_metrics, cache_metrics, websocket_metrics, api_metrics
        )
        
        return {
            'timestamp': datetime.utcnow().isoformat(),
            'overall_status': overall_status,
            'performance_score': performance_score,
            'total_alerts': len(all_alerts),
            'metrics': {
                'database': database_metrics,
                'cache': cache_metrics,
                'websocket': websocket_metrics,
                'api': api_metrics
            },
            'alerts': all_alerts,
            'recommendations': self._generate_recommendations(all_alerts)
        }
    
    def _calculate_performance_score(self, db_metrics, cache_metrics, ws_metrics, api_metrics) -> int:
        """Calculate overall performance score (0-100)."""
        
        score = 100
        
        # Database score impact (40%)
        if db_metrics.get('status') == 'error':
            score -= 40
        elif db_metrics.get('status') == 'warning':
            score -= len(db_metrics.get('alerts', [])) * 5
        
        # Cache score impact (20%)
        if cache_metrics.get('status') == 'error':
            score -= 20
        elif cache_metrics.get('status') == 'warning':
            score -= len(cache_metrics.get('alerts', [])) * 3
        
        # WebSocket score impact (20%)
        if ws_metrics.get('status') == 'error':
            score -= 20
        elif ws_metrics.get('status') == 'warning':
            score -= len(ws_metrics.get('alerts', [])) * 3
        
        # API score impact (20%)
        if api_metrics.get('status') == 'error':
            score -= 20
        elif api_metrics.get('status') == 'warning':
            score -= len(api_metrics.get('alerts', [])) * 3
        
        return max(0, score)
    
    def _generate_recommendations(self, alerts: List[str]) -> List[str]:
        """Generate performance improvement recommendations."""
        
        recommendations = []
        
        for alert in alerts:
            if 'cache hit ratio' in alert.lower():
                recommendations.append("Consider increasing database shared_buffers or adding more RAM")
            elif 'index usage' in alert.lower():
                recommendations.append("Review and add missing database indexes for frequently queried columns")
            elif 'query time' in alert.lower():
                recommendations.append("Optimize slow queries and consider query result caching")
            elif 'connections' in alert.lower():
                recommendations.append("Review connection pooling settings and application connection handling")
            elif 'bloat' in alert.lower():
                recommendations.append("Schedule VACUUM operations for tables with high bloat")
            elif 'memory usage' in alert.lower():
                recommendations.append("Consider increasing Redis memory limit or implementing cache eviction policies")
            elif 'response time' in alert.lower():
                recommendations.append("Optimize application code and consider adding caching layers")
            elif 'error rate' in alert.lower():
                recommendations.append("Review application logs and fix underlying issues causing errors")
        
        # Remove duplicates
        return list(set(recommendations))
    
    async def close(self):
        """Close monitoring connections."""
        
        # No Redis client to close
        
        if self.http_session:
            await self.http_session.close()
        
        await self.engine.dispose()


async def main():
    """Main monitoring function."""
    
    parser = argparse.ArgumentParser(description='NiceHouse RD Performance Monitor')
    parser.add_argument('--output', '-o', help='Output file for report (JSON format)')
    parser.add_argument('--continuous', '-c', action='store_true', help='Run continuous monitoring')
    parser.add_argument('--interval', '-i', type=int, default=60, help='Monitoring interval in seconds')
    parser.add_argument('--alerts-only', '-a', action='store_true', help='Show only alerts')
    
    args = parser.parse_args()
    
    monitor = PerformanceMonitor()
    
    try:
        await monitor.initialize()
        
        if args.continuous:
            print(f"🔄 Starting continuous monitoring (interval: {args.interval}s)")
            print("Press Ctrl+C to stop")
            
            while True:
                try:
                    report = await monitor.generate_performance_report()
                    
                    if args.alerts_only:
                        if report['alerts']:
                            print(f"\n⚠️ Alerts at {report['timestamp']}:")
                            for alert in report['alerts']:
                                print(f"  - {alert}")
                    else:
                        print(f"\n📊 Performance Report - {report['timestamp']}")
                        print(f"Status: {report['overall_status'].upper()}")
                        print(f"Score: {report['performance_score']}/100")
                        print(f"Alerts: {report['total_alerts']}")
                        
                        if report['alerts']:
                            print("Alerts:")
                            for alert in report['alerts']:
                                print(f"  - {alert}")
                    
                    if args.output:
                        with open(args.output, 'w') as f:
                            json.dump(report, f, indent=2)
                    
                    await asyncio.sleep(args.interval)
                    
                except KeyboardInterrupt:
                    print("\n👋 Stopping continuous monitoring")
                    break
        else:
            print("📊 Generating performance report...")
            report = await monitor.generate_performance_report()
            
            print(f"\n{'='*60}")
            print(f"NiceHouse RD Performance Report")
            print(f"Generated: {report['timestamp']}")
            print(f"{'='*60}")
            
            print(f"\n🎯 Overall Status: {report['overall_status'].upper()}")
            print(f"📈 Performance Score: {report['performance_score']}/100")
            print(f"⚠️ Total Alerts: {report['total_alerts']}")
            
            # Database metrics
            db_metrics = report['metrics']['database']
            print(f"\n🗄️ Database Performance:")
            print(f"  Status: {db_metrics.get('status', 'unknown').upper()}")
            if 'cache_performance' in db_metrics:
                print(f"  Cache Hit Ratio: {db_metrics['cache_performance']['hit_ratio_percent']}%")
                print(f"  Index Usage: {db_metrics['cache_performance']['index_usage_percent']}%")
            if 'connections' in db_metrics:
                print(f"  Active Connections: {db_metrics['connections']['active']}")
            
            # Cache metrics
            cache_metrics = report['metrics']['cache']
            print(f"\n🚀 Cache Performance:")
            print(f"  Status: {cache_metrics.get('status', 'unknown').upper()}")
            if 'hit_rate_percent' in cache_metrics:
                print(f"  Hit Rate: {cache_metrics['hit_rate_percent']}%")
            if 'memory' in cache_metrics:
                print(f"  Memory Usage: {cache_metrics['memory']['usage_percent']}%")
            
            # WebSocket metrics
            ws_metrics = report['metrics']['websocket']
            print(f"\n🔌 WebSocket Performance:")
            print(f"  Status: {ws_metrics.get('status', 'unknown').upper()}")
            if 'connections' in ws_metrics:
                print(f"  Active Connections: {ws_metrics['connections'].get('active_connections', 0)}")
            if 'performance' in ws_metrics:
                print(f"  Error Rate: {ws_metrics['performance'].get('error_rate_percent', 0)}%")
            
            # API metrics
            api_metrics = report['metrics']['api']
            print(f"\n🌐 API Performance:")
            print(f"  Status: {api_metrics.get('status', 'unknown').upper()}")
            if 'summary' in api_metrics:
                print(f"  Avg Response Time: {api_metrics['summary']['avg_response_time_ms']}ms")
                print(f"  Error Rate: {api_metrics['summary']['error_rate_percent']}%")
            
            # Alerts
            if report['alerts']:
                print(f"\n⚠️ Alerts:")
                for alert in report['alerts']:
                    print(f"  - {alert}")
            
            # Recommendations
            if report['recommendations']:
                print(f"\n💡 Recommendations:")
                for rec in report['recommendations']:
                    print(f"  - {rec}")
            
            if args.output:
                with open(args.output, 'w') as f:
                    json.dump(report, f, indent=2)
                print(f"\n📄 Report saved to: {args.output}")
    
    except Exception as e:
        logger.error(f"Monitoring failed: {e}")
        print(f"❌ Monitoring failed: {e}")
        sys.exit(1)
    
    finally:
        await monitor.close()


if __name__ == "__main__":
    asyncio.run(main())
