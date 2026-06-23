# Stardew Valley profit optimizer: data architecture and analytics pipeline

A personal data project designed to gather Stardew Valley data, normalize it into a relational database, clean up query execution paths, and calculate optimal financial strategy within the game.

The main goal of this architecture is to practice database optimization by handling complex calculations and lookups directly inside the storage engine, rather than processing everything in the application layer.

## Architecture diagram
```mermaid
erDiagram
    crops ||--o{ crops_profit : "aggregates_into"
    seeds ||--o{ crops_profit : "supplies_cost"
    artisan_goods ||--o{ goods_value : "normalizes_multipliers"
    crops ||--o{ villager_gifts : "unions_to"
    artisan_goods ||--o{ villager_gifts : "unions_to"
```
## Performance Optimization & System Analysis

To understand how MySQL handles data under the hood, I used execution path profiling to find bottlenecks, replace slow full-table scans with targeted indexes, and monitor query performance.

1. Fixing Full Table Scans (Query Optimization)

While checking query behaviors, I restructured raw text fields into standard data structures and added secondary indexes to improve search speed on frequent lookups:

    idx_villager_name: Created for the Gift Engine queries. The MySQL optimizer now drops from a full table scan directly to a single targeted row lookup (rows: 1).

    idx_goods_value: Added to isolate multi-variable calculations for Artisan goods, grouping rows by asset name (good_name) instantly.

2. Runtime Profiling with EXPLAIN ANALYZE

I audited the database layer using EXPLAIN ANALYZE to trace actual execution costs and loop counts. Here is the output for a query checking crop and seed prices:

```SQL
EXPLAIN ANALYZE 
SELECT c.crop_name, c.seed_price 
FROM crops_profit c 
WHERE c.crop_name = 'Starfruit';

-- STORAGE ENGINE RUNTIME METRICS:
-- -> Index lookup on c using idx_analysis_name (crop_name='Starfruit') 
--    (cost=37 rows=35) (actual time=0.0731..0.115 rows=35 loops=1)
```

### Key Takeaways from the Analysis:

    Latency: Time-to-first-row was clocked at 0.073ms, with the complete query resolving in 0.115ms.

    Efficiency: The optimizer handled the query in a single execution loop (loops=1), fetching exactly the 35 required rows. This ensures the query stays light and won't spike CPU usage unnecessarily.

    Safe Migrations: Database setup scripts use basic conditional checks (IF NOT EXISTS) to allow the schema to tear down and rebuild smoothly during development without data duplication or constraint failures.

## Project Roadmap
🟩 Phase 1: Ingestion & Setup (Complete)

    Raw data extraction from game data endpoints.

    Preliminary storage into baseline tables.

🟩 Phase 2: Database Standardization & Indexing (Complete)

    Added Auto-Increment Primary Keys (id) across all entities.

    Created unified analytics views (crops_profit, goods_value).

    Configured and verified secondary index performance using EXPLAIN.

🟨 Phase 3: Analytics & Modeling (Current Step)

Moving calculations into a Jupyter Notebook to model game loops and calculate yields:

    Seasonal ROI Matrix: Algorithm to track single-harvest vs. multi-harvest crops within the strict 28-day constraints of a game season.

    Processing Multipliers: Simulating the production line (Seed Cost --> Crop Price --> Keg/Preserve Jar Multipliers --> Cask Aging, including the Artisan 40% profession perk).

    Risk Assessment: Mapping out initial investment gold margins for early-game setups.

🟦 Phase 4: REST API (FastAPI Layer)

    Developing asynchronous endpoints to expose the optimized database layers.

    Using Pydantic schemas for data validation and type safety.

    Matching query parameters directly with the database indexes (idx_villager_name) for quick API response times.

🟦 Phase 5: Dashboard Visualization

    Building a simple UI to visualize seasonal profit curves, break-even graphs, and villager gift preferences.