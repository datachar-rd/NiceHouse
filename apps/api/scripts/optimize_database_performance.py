#!/usr/bin/env python3
"""
Database performance optimization script.
Creates indexes, analyzes query performance, and optimizes database settings.
"""

import asyncio
import logging
import sys
import time
from typing import Dict, List, Any
from datetime import datetime, timedelta

import asyncpg
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

# Add the parent directory to the path so we can import from app
sys.path.append('..')

from app.config import get_settings
from app.services.performance_optimization_service import performance_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


class DatabaseOptimizer:
    """Database performance optimizer."""
    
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
    
    async def analyze_query_performance(self) -> Dict[str, Any]:
        """Analyze query performance and identify slow queries."""
        
        logger.info("Analyzing query performance...")
        
        async with self.session_factory() as session:
            try:
                # Enable pg_stat_statements if not already enabled
                await session.execute(text("CREATE EXTENSION IF NOT EXISTS pg_stat_statements"))
                
                # Get slow queries
                slow_queries_result = await session.execute(text("""
                    SELECT 
                        query,
                        calls,
                        total_time,
                        mean_time,
                        stddev_time,
                        rows,
                        100.0 * shared_blks_hit / nullif(shared_blks_hit + shared_blks_read, 0) AS hit_percent
                    FROM pg_stat_statements 
                    WHERE mean_time > 100  -- Queries taking more than 100ms on average
                    ORDER BY mean_time DESC
                    LIMIT 20
                """))
                
                slow_queries = []
                for row in slow_queries_result:
                    slow_queries.append({
                        'query': row.query[:200] + '...' if len(row.query) > 200 else row.query,
                        'calls': row.calls,
                        'total_time_ms': round(row.total_time, 2),
                        'mean_time_ms': round(row.mean_time, 2),
                        'stddev_time_ms': round(row.stddev_time or 0, 2),
                        'rows': row.rows,
                        'cache_hit_percent': round(row.hit_percent or 0, 2)
                    })
                
                # Get table statistics
                table_stats_result = await session.execute(text("""
                    SELECT 
                        schemaname,
                        tablename,
                        n_tup_ins as inserts,
                        n_tup_upd as updates,
                        n_tup_del as deletes,
                        n_live_tup as live_tuples,
                        n_dead_tup as dead_tuples,
                        last_vacuum,
                        last_autovacuum,
                        last_analyze,
                        last_autoanalyze
                    FROM pg_stat_user_tables 
                    WHERE schemaname = 'public'
                    ORDER BY n_live_tup DESC
                """))
                
                table_stats = []
                for row in table_stats_result:
                    table_stats.append({
                        'table': row.tablename,
                        'inserts': row.inserts,
                        'updates': row.updates,
                        'deletes': row.deletes,
                        'live_tuples': row.live_tuples,
                        'dead_tuples': row.dead_tuples,
                        'dead_tuple_ratio': round((row.dead_tuples / max(row.live_tuples, 1)) * 100, 2),
                        'last_vacuum': row.last_vacuum,
                        'last_analyze': row.last_analyze
                    })
                
                # Get index usage statistics
                index_stats_result = await session.execute(text("""
                    SELECT 
                        schemaname,
                        tablename,
                        indexname,
                        idx_tup_read,
                        idx_tup_fetch,
                        idx_scan
                    FROM pg_stat_user_indexes 
                    WHERE schemaname = 'public'
                    ORDER BY idx_scan DESC
                """))
                
                index_stats = []
                for row in index_stats_result:
                    index_stats.append({
                        'table': row.tablename,
                        'index': row.indexname,
                        'tuples_read': row.idx_tup_read,
                        'tuples_fetched': row.idx_tup_fetch,
                        'scans': row.idx_scan
                    })
                
                await session.commit()
                
                return {
                    'slow_queries': slow_queries,
                    'table_statistics': table_stats,
                    'index_statistics': index_stats,
                    'analysis_timestamp': datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                logger.error(f"Query performance analysis failed: {e}")
                await session.rollback()
                return {'error': str(e)}
    
    async def create_performance_indexes(self) -> Dict[str, Any]:
        """Create performance-optimized indexes."""
        
        logger.info("Creating performance indexes...")
        
        async with self.session_factory() as session:
            try:
                # Use the performance service to create indexes
                await performance_service.create_performance_indexes(session)
                
                # Additional custom indexes for specific use cases
                custom_indexes = [
                    # Property search optimization with partial indexes
                    """CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_properties_active_featured 
                       ON properties (featured DESC, created_at DESC) 
                       WHERE is_deleted = false AND status = 'active'""",
                    
                    # Chat performance optimization
                    """CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_messages_conversation_unread 
                       ON messages (conversation_id, created_at DESC) 
                       WHERE is_deleted = false AND is_read = false""",
                    
                    # Analytics optimization with time-based partitioning support
                    """CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_analytics_events_time_user 
                       ON analytics_events (timestamp DESC, user_id) 
                       WHERE user_id IS NOT NULL""",
                    
                    # Tour scheduling optimization
                    """CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_tours_upcoming 
                       ON tours (scheduled_at ASC, status) 
                       WHERE is_deleted = false AND scheduled_at > NOW()""",
                    
                    # User verification optimization
                    """CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_identity_verifications_pending 
                       ON identity_verifications (created_at DESC) 
                       WHERE verification_status = 'pending'""",
                ]
                
                created_indexes = []
                failed_indexes = []
                
                for index_sql in custom_indexes:
                    try:
                        await session.execute(text(index_sql))
                        index_name = index_sql.split('idx_')[1].split(' ')[0]
                        created_indexes.append(index_name)
                        logger.info(f"Created index: {index_name}")
                    except Exception as e:
                        failed_indexes.append({
                            'index': index_sql.split('idx_')[1].split(' ')[0] if 'idx_' in index_sql else 'unknown',
                            'error': str(e)
                        })
                        logger.warning(f"Failed to create index: {e}")
                
                await session.commit()
                
                return {
                    'created_indexes': created_indexes,
                    'failed_indexes': failed_indexes,
                    'total_created': len(created_indexes),
                    'total_failed': len(failed_indexes)
                }
                
            except Exception as e:
                logger.error(f"Index creation failed: {e}")
                await session.rollback()
                return {'error': str(e)}
    
    async def optimize_table_statistics(self) -> Dict[str, Any]:
        """Update table statistics for better query planning."""
        
        logger.info("Updating table statistics...")
        
        async with self.session_factory() as session:
            try:
                # Get all user tables
                tables_result = await session.execute(text("""
                    SELECT tablename 
                    FROM pg_tables 
                    WHERE schemaname = 'public'
                    ORDER BY tablename
                """))
                
                tables = [row.tablename for row in tables_result]
                analyzed_tables = []
                failed_tables = []
                
                for table in tables:
                    try:
                        # Analyze table to update statistics
                        await session.execute(text(f"ANALYZE {table}"))
                        analyzed_tables.append(table)
                        logger.info(f"Analyzed table: {table}")
                    except Exception as e:
                        failed_tables.append({'table': table, 'error': str(e)})
                        logger.warning(f"Failed to analyze table {table}: {e}")
                
                await session.commit()
                
                return {
                    'analyzed_tables': analyzed_tables,
                    'failed_tables': failed_tables,
                    'total_analyzed': len(analyzed_tables),
                    'total_failed': len(failed_tables)
                }
                
            except Exception as e:
                logger.error(f"Table statistics optimization failed: {e}")
                await session.rollback()
                return {'error': str(e)}
    
    async def vacuum_and_reindex(self, full_vacuum: bool = False) -> Dict[str, Any]:
        """Perform vacuum and reindex operations."""
        
        logger.info(f"Performing {'FULL ' if full_vacuum else ''}VACUUM and REINDEX...")
        
        # Note: VACUUM and REINDEX cannot be run in a transaction
        # We need to use autocommit mode
        
        try:
            # Create a direct connection for VACUUM operations
            conn = await asyncpg.connect(settings.DATABASE_URL.replace('+asyncpg', ''))
            
            # Get all user tables
            tables = await conn.fetch("""
                SELECT tablename 
                FROM pg_tables 
                WHERE schemaname = 'public'
                ORDER BY tablename
            """)
            
            vacuumed_tables = []
            reindexed_tables = []
            failed_operations = []
            
            for table_row in tables:
                table = table_row['tablename']
                
                try:
                    # Vacuum table
                    vacuum_cmd = f"VACUUM {'FULL ' if full_vacuum else ''}ANALYZE {table}"
                    await conn.execute(vacuum_cmd)
                    vacuumed_tables.append(table)
                    logger.info(f"Vacuumed table: {table}")
                    
                    # Reindex table
                    await conn.execute(f"REINDEX TABLE {table}")
                    reindexed_tables.append(table)
                    logger.info(f"Reindexed table: {table}")
                    
                except Exception as e:
                    failed_operations.append({
                        'table': table,
                        'operation': 'vacuum_reindex',
                        'error': str(e)
                    })
                    logger.warning(f"Failed to vacuum/reindex table {table}: {e}")
            
            await conn.close()
            
            return {
                'vacuumed_tables': vacuumed_tables,
                'reindexed_tables': reindexed_tables,
                'failed_operations': failed_operations,
                'full_vacuum': full_vacuum,
                'total_vacuumed': len(vacuumed_tables),
                'total_reindexed': len(reindexed_tables),
                'total_failed': len(failed_operations)
            }
            
        except Exception as e:
            logger.error(f"Vacuum and reindex failed: {e}")
            return {'error': str(e)}
    
    async def check_database_health(self) -> Dict[str, Any]:
        """Check overall database health and performance."""
        
        logger.info("Checking database health...")
        
        async with self.session_factory() as session:
            try:
                # Database size and connection info
                db_info_result = await session.execute(text("""
                    SELECT 
                        pg_database_size(current_database()) as db_size,
                        current_database() as db_name,
                        version() as pg_version
                """))
                
                db_info = db_info_result.first()
                
                # Connection statistics
                conn_stats_result = await session.execute(text("""
                    SELECT 
                        count(*) as total_connections,
                        count(*) FILTER (WHERE state = 'active') as active_connections,
                        count(*) FILTER (WHERE state = 'idle') as idle_connections,
                        count(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
                    FROM pg_stat_activity
                    WHERE datname = current_database()
                """))
                
                conn_stats = conn_stats_result.first()
                
                # Cache hit ratio
                cache_hit_result = await session.execute(text("""
                    SELECT 
                        sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) * 100 as cache_hit_ratio
                    FROM pg_statio_user_tables
                """))
                
                cache_hit = cache_hit_result.scalar() or 0
                
                # Index usage ratio
                index_usage_result = await session.execute(text("""
                    SELECT 
                        100 * sum(idx_tup_fetch) / (sum(seq_tup_read) + sum(idx_tup_fetch)) as index_usage_ratio
                    FROM pg_stat_user_tables
                    WHERE seq_tup_read + idx_tup_fetch > 0
                """))
                
                index_usage = index_usage_result.scalar() or 0
                
                # Bloat estimation for largest tables
                bloat_result = await session.execute(text("""
                    SELECT 
                        tablename,
                        n_live_tup,
                        n_dead_tup,
                        CASE 
                            WHEN n_live_tup > 0 
                            THEN round((n_dead_tup::float / n_live_tup::float) * 100, 2)
                            ELSE 0 
                        END as bloat_ratio
                    FROM pg_stat_user_tables
                    WHERE n_live_tup > 1000
                    ORDER BY n_dead_tup DESC
                    LIMIT 10
                """))
                
                bloat_stats = []
                for row in bloat_result:
                    bloat_stats.append({
                        'table': row.tablename,
                        'live_tuples': row.n_live_tup,
                        'dead_tuples': row.n_dead_tup,
                        'bloat_ratio': row.bloat_ratio
                    })
                
                # Performance recommendations
                recommendations = []
                
                if cache_hit < 95:
                    recommendations.append("Consider increasing shared_buffers - cache hit ratio is low")
                
                if index_usage < 80:
                    recommendations.append("Consider adding indexes - index usage ratio is low")
                
                if conn_stats.idle_in_transaction > 5:
                    recommendations.append("High number of idle in transaction connections - check application connection handling")
                
                for bloat in bloat_stats:
                    if bloat['bloat_ratio'] > 20:
                        recommendations.append(f"Table {bloat['table']} has high bloat ratio ({bloat['bloat_ratio']}%) - consider VACUUM FULL")
                
                return {
                    'database_info': {
                        'name': db_info.db_name,
                        'size_bytes': db_info.db_size,
                        'size_mb': round(db_info.db_size / 1024 / 1024, 2),
                        'version': db_info.pg_version
                    },
                    'connections': {
                        'total': conn_stats.total_connections,
                        'active': conn_stats.active_connections,
                        'idle': conn_stats.idle_connections,
                        'idle_in_transaction': conn_stats.idle_in_transaction
                    },
                    'performance_metrics': {
                        'cache_hit_ratio': round(cache_hit, 2),
                        'index_usage_ratio': round(index_usage, 2)
                    },
                    'bloat_statistics': bloat_stats,
                    'recommendations': recommendations,
                    'health_score': self._calculate_health_score(cache_hit, index_usage, bloat_stats),
                    'check_timestamp': datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                logger.error(f"Database health check failed: {e}")
                return {'error': str(e)}
    
    def _calculate_health_score(self, cache_hit: float, index_usage: float, bloat_stats: List[Dict]) -> int:
        """Calculate overall database health score (0-100)."""
        
        score = 100
        
        # Deduct points for low cache hit ratio
        if cache_hit < 95:
            score -= (95 - cache_hit) * 2
        
        # Deduct points for low index usage
        if index_usage < 80:
            score -= (80 - index_usage) * 1.5
        
        # Deduct points for high bloat
        for bloat in bloat_stats:
            if bloat['bloat_ratio'] > 20:
                score -= min(bloat['bloat_ratio'] - 20, 20)
        
        return max(0, int(score))
    
    async def close(self):
        """Close database connections."""
        await self.engine.dispose()


async def main():
    """Main optimization function."""
    
    optimizer = DatabaseOptimizer()
    
    try:
        print("🔍 Starting database performance optimization...")
        print("=" * 60)
        
        # 1. Check database health
        print("\n1. Checking database health...")
        health_result = await optimizer.check_database_health()
        
        if 'error' not in health_result:
            print(f"   Database: {health_result['database_info']['name']}")
            print(f"   Size: {health_result['database_info']['size_mb']} MB")
            print(f"   Cache hit ratio: {health_result['performance_metrics']['cache_hit_ratio']}%")
            print(f"   Index usage ratio: {health_result['performance_metrics']['index_usage_ratio']}%")
            print(f"   Health score: {health_result['health_score']}/100")
            
            if health_result['recommendations']:
                print("\n   Recommendations:")
                for rec in health_result['recommendations']:
                    print(f"   - {rec}")
        else:
            print(f"   ❌ Health check failed: {health_result['error']}")
        
        # 2. Analyze query performance
        print("\n2. Analyzing query performance...")
        perf_result = await optimizer.analyze_query_performance()
        
        if 'error' not in perf_result:
            slow_queries = perf_result['slow_queries']
            print(f"   Found {len(slow_queries)} slow queries")
            
            if slow_queries:
                print("   Top 5 slowest queries:")
                for i, query in enumerate(slow_queries[:5], 1):
                    print(f"   {i}. {query['mean_time_ms']}ms avg - {query['calls']} calls")
                    print(f"      {query['query']}")
        else:
            print(f"   ❌ Performance analysis failed: {perf_result['error']}")
        
        # 3. Create performance indexes
        print("\n3. Creating performance indexes...")
        index_result = await optimizer.create_performance_indexes()
        
        if 'error' not in index_result:
            print(f"   ✅ Created {index_result['total_created']} indexes")
            if index_result['total_failed'] > 0:
                print(f"   ⚠️ Failed to create {index_result['total_failed']} indexes")
        else:
            print(f"   ❌ Index creation failed: {index_result['error']}")
        
        # 4. Update table statistics
        print("\n4. Updating table statistics...")
        stats_result = await optimizer.optimize_table_statistics()
        
        if 'error' not in stats_result:
            print(f"   ✅ Analyzed {stats_result['total_analyzed']} tables")
            if stats_result['total_failed'] > 0:
                print(f"   ⚠️ Failed to analyze {stats_result['total_failed']} tables")
        else:
            print(f"   ❌ Statistics update failed: {stats_result['error']}")
        
        # 5. Optional: Vacuum and reindex (ask user)
        print("\n5. Vacuum and reindex operations...")
        print("   This step can take a long time and may impact performance.")
        
        # For automated runs, skip vacuum. For manual runs, you could add user input here.
        print("   Skipping vacuum operations (run manually if needed)")
        
        print("\n" + "=" * 60)
        print("🎉 Database optimization completed!")
        
        # Final health check
        print("\n📊 Final health check...")
        final_health = await optimizer.check_database_health()
        if 'error' not in final_health:
            print(f"   Final health score: {final_health['health_score']}/100")
        
    except Exception as e:
        logger.error(f"Optimization failed: {e}")
        print(f"❌ Optimization failed: {e}")
    
    finally:
        await optimizer.close()


if __name__ == "__main__":
    asyncio.run(main())