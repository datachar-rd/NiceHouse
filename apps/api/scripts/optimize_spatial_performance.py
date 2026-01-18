#!/usr/bin/env python3
"""
PostGIS Spatial Performance Optimization Script for NiceHouse RD

This script optimizes PostGIS spatial indexes and configurations for maximum 
geospatial search performance in the Dominican Republic real estate system.

Usage:
    python scripts/optimize_spatial_performance.py [--analyze] [--vacuum] [--stats]
"""

import asyncio
import argparse
import sys
import os
from typing import Dict, List, Any
from datetime import datetime

# Add parent directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import text
from app.database import get_db_session
from app.config import get_settings

class SpatialPerformanceOptimizer:
    """Optimize PostGIS spatial performance for NiceHouse RD."""
    
    def __init__(self):
        self.settings = get_settings()
        
    async def run_optimization(self, analyze: bool = True, vacuum: bool = True, 
                             update_stats: bool = True) -> Dict[str, Any]:
        """Run comprehensive spatial optimization."""
        
        print("🚀 Starting PostGIS spatial performance optimization...")
        print(f"📊 Database: {self.settings.database.name}")
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'optimizations': [],
            'statistics': {},
            'recommendations': []
        }
        
        async with get_db_session() as db:
            try:
                # 1. Verify PostGIS installation and version
                await self._check_postgis_version(db, results)
                
                # 2. Optimize spatial indexes
                await self._optimize_spatial_indexes(db, results)
                
                # 3. Update spatial statistics
                if update_stats:
                    await self._update_spatial_statistics(db, results)
                
                # 4. Analyze table statistics
                if analyze:
                    await self._analyze_tables(db, results)
                
                # 5. Vacuum spatial indexes
                if vacuum:
                    await self._vacuum_spatial_tables(db, results)
                
                # 6. Check query performance
                await self._check_query_performance(db, results)
                
                # 7. Generate optimization recommendations
                await self._generate_recommendations(db, results)
                
                print("✅ PostGIS spatial optimization completed successfully!")
                return results
                
            except Exception as e:
                print(f"❌ Optimization failed: {e}")
                results['error'] = str(e)
                return results
    
    async def _check_postgis_version(self, db, results: Dict[str, Any]):
        """Check PostGIS version and extensions."""
        print("🔍 Checking PostGIS version and extensions...")
        
        # Check PostGIS version
        result = await db.execute(text("SELECT PostGIS_Version()"))
        postgis_version = result.scalar()
        
        # Check installed extensions
        result = await db.execute(text("""
            SELECT extname, extversion 
            FROM pg_extension 
            WHERE extname IN ('postgis', 'postgis_topology', 'postgis_raster')
        """))
        extensions = result.fetchall()
        
        results['postgis_info'] = {
            'version': postgis_version,
            'extensions': {ext.extname: ext.extversion for ext in extensions}
        }
        
        print(f"✅ PostGIS Version: {postgis_version}")
        for ext in extensions:
            print(f"   📦 {ext.extname}: {ext.extversion}")
    
    async def _optimize_spatial_indexes(self, db, results: Dict[str, Any]):
        """Optimize and verify spatial indexes."""
        print("🔧 Optimizing spatial indexes...")
        
        spatial_tables = [
            ('properties', 'location'),
            ('dominican_provinces', 'center_point'),
            ('dominican_provinces', 'boundary'),
            ('dominican_municipalities', 'center_point'), 
            ('dominican_municipalities', 'boundary'),
            ('popular_sectors', 'center_point'),
            ('popular_sectors', 'boundary'),
            ('points_of_interest', 'location')
        ]
        
        index_optimizations = []
        
        for table, column in spatial_tables:
            # Check if index exists and its performance
            result = await db.execute(text(f"""
                SELECT schemaname, tablename, indexname, idx_tup_read, idx_tup_fetch
                FROM pg_stat_user_indexes 
                WHERE tablename = '{table}' 
                AND indexname LIKE '%{column}%'
            """))
            index_stats = result.fetchall()
            
            if not index_stats:
                # Create missing spatial index
                index_name = f"idx_{table}_{column}_gist"
                try:
                    await db.execute(text(f"""
                        CREATE INDEX IF NOT EXISTS {index_name} 
                        ON {table} USING GIST ({column})
                    """))
                    index_optimizations.append({
                        'table': table,
                        'column': column,
                        'action': 'created_index',
                        'index_name': index_name
                    })
                    print(f"   ✅ Created spatial index: {index_name}")
                except Exception as e:
                    print(f"   ❌ Failed to create index {index_name}: {e}")
            else:
                # Index exists, check if it needs reindexing
                for stat in index_stats:
                    if stat.idx_tup_read > 1000 and stat.idx_tup_fetch / max(stat.idx_tup_read, 1) < 0.1:
                        try:
                            await db.execute(text(f"REINDEX INDEX {stat.indexname}"))
                            index_optimizations.append({
                                'table': table,
                                'column': column,
                                'action': 'reindexed',
                                'index_name': stat.indexname,
                                'reason': 'low_selectivity'
                            })
                            print(f"   🔄 Reindexed: {stat.indexname}")
                        except Exception as e:
                            print(f"   ⚠️  Could not reindex {stat.indexname}: {e}")
        
        # Create composite spatial indexes for common queries
        composite_indexes = [
            {
                'table': 'properties',
                'name': 'idx_properties_location_status_type',
                'definition': 'location, status, property_type',
                'method': 'GIST'
            },
            {
                'table': 'properties', 
                'name': 'idx_properties_location_price',
                'definition': 'location, price',
                'method': 'GIST'
            },
            {
                'table': 'points_of_interest',
                'name': 'idx_pois_location_category',
                'definition': 'location, category', 
                'method': 'GIST'
            }
        ]
        
        for idx in composite_indexes:
            try:
                await db.execute(text(f"""
                    CREATE INDEX IF NOT EXISTS {idx['name']}
                    ON {idx['table']} USING {idx['method']} ({idx['definition']})
                """))
                index_optimizations.append({
                    'table': idx['table'],
                    'action': 'created_composite_index',
                    'index_name': idx['name']
                })
                print(f"   ✅ Ensured composite index: {idx['name']}")
            except Exception as e:
                print(f"   ⚠️  Composite index {idx['name']} issue: {e}")
        
        results['optimizations'].extend(index_optimizations)
    
    async def _update_spatial_statistics(self, db, results: Dict[str, Any]):
        """Update spatial statistics for better query planning."""
        print("📊 Updating spatial statistics...")
        
        spatial_tables = ['properties', 'dominican_provinces', 'dominican_municipalities', 
                         'popular_sectors', 'points_of_interest']
        
        statistics_updates = []
        
        for table in spatial_tables:
            try:
                # Update geometry statistics
                await db.execute(text(f"""
                    SELECT UpdateGeometrySRID('{table}', 'location', 4326)
                    WHERE EXISTS (SELECT 1 FROM information_schema.columns 
                                  WHERE table_name = '{table}' AND column_name = 'location')
                """))
                
                # Update table statistics
                await db.execute(text(f"ANALYZE {table}"))
                
                statistics_updates.append({
                    'table': table,
                    'action': 'updated_statistics'
                })
                print(f"   ✅ Updated statistics: {table}")
                
            except Exception as e:
                print(f"   ⚠️  Statistics update failed for {table}: {e}")
        
        results['optimizations'].extend(statistics_updates)
    
    async def _analyze_tables(self, db, results: Dict[str, Any]):
        """Analyze table statistics for performance optimization."""
        print("🔍 Analyzing table statistics...")
        
        # Get table sizes and row counts
        result = await db.execute(text("""
            SELECT 
                schemaname,
                tablename,
                n_tup_ins as inserts,
                n_tup_upd as updates, 
                n_tup_del as deletes,
                n_live_tup as live_rows,
                n_dead_tup as dead_rows,
                last_vacuum,
                last_autovacuum,
                last_analyze,
                last_autoanalyze
            FROM pg_stat_user_tables 
            WHERE tablename IN ('properties', 'dominican_provinces', 'dominican_municipalities', 
                               'popular_sectors', 'points_of_interest')
            ORDER BY n_live_tup DESC
        """))
        
        table_stats = []
        for row in result:
            stats = {
                'table': row.tablename,
                'live_rows': row.live_rows,
                'dead_rows': row.dead_rows,
                'dead_row_ratio': row.dead_rows / max(row.live_rows, 1),
                'last_analyze': row.last_analyze.isoformat() if row.last_analyze else None,
                'needs_vacuum': row.dead_rows > 1000 and (row.dead_rows / max(row.live_rows, 1)) > 0.1
            }
            table_stats.append(stats)
            
        results['statistics']['tables'] = table_stats
        
        # Get spatial index statistics
        result = await db.execute(text("""
            SELECT 
                schemaname,
                tablename,
                indexname,
                idx_scan as index_scans,
                idx_tup_read as tuples_read,
                idx_tup_fetch as tuples_fetched
            FROM pg_stat_user_indexes 
            WHERE indexname LIKE '%gist%'
            AND tablename IN ('properties', 'dominican_provinces', 'dominican_municipalities', 
                             'popular_sectors', 'points_of_interest')
            ORDER BY idx_scan DESC
        """))
        
        index_stats = []
        for row in result:
            stats = {
                'table': row.tablename,
                'index': row.indexname,
                'scans': row.index_scans,
                'tuples_read': row.tuples_read,
                'tuples_fetched': row.tuples_fetched,
                'selectivity': row.tuples_fetched / max(row.tuples_read, 1) if row.tuples_read else 0
            }
            index_stats.append(stats)
            
        results['statistics']['indexes'] = index_stats
        
        print(f"   📊 Analyzed {len(table_stats)} tables and {len(index_stats)} indexes")
    
    async def _vacuum_spatial_tables(self, db, results: Dict[str, Any]):
        """Vacuum tables that need maintenance."""
        print("🧹 Vacuuming spatial tables...")
        
        vacuum_operations = []
        
        # Get tables that need vacuuming
        tables_needing_vacuum = [
            stats['table'] for stats in results.get('statistics', {}).get('tables', [])
            if stats.get('needs_vacuum', False)
        ]
        
        for table in tables_needing_vacuum:
            try:
                await db.execute(text(f"VACUUM ANALYZE {table}"))
                vacuum_operations.append({
                    'table': table,
                    'action': 'vacuum_analyze'
                })
                print(f"   ✅ Vacuumed: {table}")
            except Exception as e:
                print(f"   ⚠️  Vacuum failed for {table}: {e}")
        
        results['optimizations'].extend(vacuum_operations)
    
    async def _check_query_performance(self, db, results: Dict[str, Any]):
        """Check performance of common spatial queries."""
        print("⏱️  Checking query performance...")
        
        performance_tests = []
        
        # Test 1: Radius search performance
        start_time = datetime.now()
        result = await db.execute(text("""
            EXPLAIN ANALYZE
            SELECT COUNT(*) 
            FROM properties p
            WHERE ST_DWithin(
                p.location::geography,
                ST_SetSRID(ST_MakePoint(-69.9312, 18.4861), 4326)::geography,
                10000
            ) AND p.status = 'disponible'
        """))
        end_time = datetime.now()
        
        execution_time = (end_time - start_time).total_seconds() * 1000
        performance_tests.append({
            'query_type': 'radius_search',
            'execution_time_ms': execution_time,
            'meets_target': execution_time < 100  # Target: < 100ms
        })
        
        # Test 2: POI proximity search
        start_time = datetime.now()
        result = await db.execute(text("""
            EXPLAIN ANALYZE
            SELECT COUNT(*)
            FROM properties p
            WHERE EXISTS (
                SELECT 1 FROM points_of_interest poi
                WHERE poi.category = 'beach'
                AND ST_DWithin(
                    p.location::geography,
                    poi.location::geography,
                    5000
                )
            )
        """))
        end_time = datetime.now()
        
        execution_time = (end_time - start_time).total_seconds() * 1000
        performance_tests.append({
            'query_type': 'poi_proximity',
            'execution_time_ms': execution_time,
            'meets_target': execution_time < 150  # Target: < 150ms
        })
        
        # Test 3: Bounding box search
        start_time = datetime.now()
        result = await db.execute(text("""
            EXPLAIN ANALYZE
            SELECT COUNT(*)
            FROM properties p
            WHERE ST_Within(
                p.location,
                ST_MakeEnvelope(-70.0, 18.0, -69.0, 19.0, 4326)
            ) AND p.status = 'disponible'
        """))
        end_time = datetime.now()
        
        execution_time = (end_time - start_time).total_seconds() * 1000
        performance_tests.append({
            'query_type': 'bbox_search',
            'execution_time_ms': execution_time,
            'meets_target': execution_time < 50  # Target: < 50ms
        })
        
        results['statistics']['performance_tests'] = performance_tests
        
        avg_performance = sum(test['execution_time_ms'] for test in performance_tests) / len(performance_tests)
        print(f"   ⏱️  Average query time: {avg_performance:.2f}ms")
        
        passing_tests = sum(1 for test in performance_tests if test['meets_target'])
        print(f"   ✅ {passing_tests}/{len(performance_tests)} performance tests passed")
    
    async def _generate_recommendations(self, db, results: Dict[str, Any]):
        """Generate performance optimization recommendations."""
        print("💡 Generating optimization recommendations...")
        
        recommendations = []
        
        # Check spatial index usage
        index_stats = results.get('statistics', {}).get('indexes', [])
        unused_indexes = [idx for idx in index_stats if idx['scans'] == 0]
        if unused_indexes:
            recommendations.append({
                'type': 'unused_indexes',
                'priority': 'medium',
                'description': f"Found {len(unused_indexes)} unused spatial indexes that could be dropped",
                'action': 'Consider dropping unused indexes to reduce maintenance overhead'
            })
        
        # Check table maintenance needs
        table_stats = results.get('statistics', {}).get('tables', [])
        tables_needing_maintenance = [t for t in table_stats if t.get('needs_vacuum', False)]
        if tables_needing_maintenance:
            recommendations.append({
                'type': 'table_maintenance',
                'priority': 'high', 
                'description': f"Tables need vacuuming: {[t['table'] for t in tables_needing_maintenance]}",
                'action': 'Run VACUUM ANALYZE on tables with high dead tuple ratio'
            })
        
        # Check query performance
        performance_tests = results.get('statistics', {}).get('performance_tests', [])
        slow_queries = [test for test in performance_tests if not test['meets_target']]
        if slow_queries:
            recommendations.append({
                'type': 'query_performance',
                'priority': 'high',
                'description': f"Slow queries detected: {[q['query_type'] for q in slow_queries]}",
                'action': 'Consider adding more specific indexes or optimizing query structure'
            })
        
        # PostGIS configuration recommendations
        recommendations.extend([
            {
                'type': 'postgis_config',
                'priority': 'medium',
                'description': 'Enable PostGIS query parallelization',
                'action': 'SET max_parallel_workers_per_gather = 4; for complex spatial queries'
            },
            {
                'type': 'memory_config', 
                'priority': 'medium',
                'description': 'Increase work_mem for spatial operations',
                'action': 'SET work_mem = \'256MB\'; for large spatial queries'
            },
            {
                'type': 'maintenance',
                'priority': 'low',
                'description': 'Schedule regular spatial index maintenance',
                'action': 'Run REINDEX CONCURRENTLY weekly on spatial indexes'
            }
        ])
        
        # Dominican Republic specific recommendations
        recommendations.extend([
            {
                'type': 'dr_optimization',
                'priority': 'medium',
                'description': 'Create province-based partial indexes',
                'action': 'CREATE INDEX ON properties USING GIST (location) WHERE province = \'Santo Domingo\''
            },
            {
                'type': 'dr_caching',
                'priority': 'low', 
                'description': 'Cache popular search areas',
                'action': 'Consider materialized views for Punta Cana, Santo Domingo metro searches'
            }
        ])
        
        results['recommendations'] = recommendations
        print(f"   💡 Generated {len(recommendations)} optimization recommendations")
    
    async def print_summary(self, results: Dict[str, Any]):
        """Print optimization summary."""
        print("\n" + "="*60)
        print("📋 SPATIAL OPTIMIZATION SUMMARY")
        print("="*60)
        
        print(f"\n🕒 Completed: {results['timestamp']}")
        
        if 'postgis_info' in results:
            print(f"\n📦 PostGIS Version: {results['postgis_info']['version']}")
        
        optimizations = results.get('optimizations', [])
        if optimizations:
            print(f"\n✅ Optimizations Applied: {len(optimizations)}")
            for opt in optimizations[:5]:  # Show first 5
                print(f"   • {opt.get('action', 'unknown')}: {opt.get('table', opt.get('index_name', 'N/A'))}")
            if len(optimizations) > 5:
                print(f"   • ... and {len(optimizations) - 5} more")
        
        # Performance summary
        perf_tests = results.get('statistics', {}).get('performance_tests', [])
        if perf_tests:
            print(f"\n⏱️  Query Performance:")
            for test in perf_tests:
                status = "✅" if test['meets_target'] else "❌"
                print(f"   {status} {test['query_type']}: {test['execution_time_ms']:.2f}ms")
        
        # Recommendations
        recommendations = results.get('recommendations', [])
        if recommendations:
            high_priority = [r for r in recommendations if r['priority'] == 'high']
            if high_priority:
                print(f"\n🔥 High Priority Recommendations:")
                for rec in high_priority:
                    print(f"   • {rec['description']}")
                    print(f"     Action: {rec['action']}")
        
        print("\n" + "="*60)
        
        # Overall health score
        total_tests = len(perf_tests) if perf_tests else 1
        passing_tests = sum(1 for test in perf_tests if test.get('meets_target', False))
        health_score = (passing_tests / total_tests) * 100
        
        if health_score >= 80:
            print("🟢 Spatial Performance: EXCELLENT")
        elif health_score >= 60:
            print("🟡 Spatial Performance: GOOD") 
        else:
            print("🔴 Spatial Performance: NEEDS ATTENTION")
        
        print(f"Score: {health_score:.1f}%")
        print("="*60)


async def main():
    """Main function."""
    parser = argparse.ArgumentParser(description='Optimize PostGIS spatial performance')
    parser.add_argument('--analyze', action='store_true', default=True,
                       help='Run table analysis (default: True)')
    parser.add_argument('--vacuum', action='store_true', default=False,
                       help='Run vacuum on tables that need it')
    parser.add_argument('--stats', action='store_true', default=True,
                       help='Update spatial statistics (default: True)')
    
    args = parser.parse_args()
    
    optimizer = SpatialPerformanceOptimizer()
    results = await optimizer.run_optimization(
        analyze=args.analyze,
        vacuum=args.vacuum,
        update_stats=args.stats
    )
    
    await optimizer.print_summary(results)
    
    # Return appropriate exit code
    if 'error' in results:
        return 1
    
    # Check if any high priority recommendations exist
    high_priority_recs = [
        r for r in results.get('recommendations', []) 
        if r['priority'] == 'high'
    ]
    
    if high_priority_recs:
        print(f"\n⚠️  {len(high_priority_recs)} high priority issues detected!")
        return 2
    
    return 0

if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)