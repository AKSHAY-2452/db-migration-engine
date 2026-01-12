# Docker Setup & Migration Testing Guide

This guide walks you through setting up a Docker PostgreSQL container with sample tables and running the migration pipeline.

## Prerequisites

- Docker & Docker Compose installed
- Python 3.8+
- Your migration engine code in this directory

## Step 1: Start the Docker Container

Open PowerShell in the project directory and run:

```powershell
docker-compose up -d
```

This will:
- Create a PostgreSQL 15 container
- Create database `source_db` with user `migration_user` / password `migration_pass`
- Automatically run `init_db.sql` to create tables and sample data

**Verify container is running:**
```powershell
docker-compose ps
```

**Wait for health check to pass:**
```powershell
docker-compose logs postgres
```

Look for: `database system is ready to accept connections`

## Step 2: Verify Database Setup

### Option A: Using Docker (psql inside container)
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "\dt"
```

Expected output:
```
         List of relations
 Schema |  Name   | Type  | Owner
--------+---------+-------+---
 public | customers | table | migration_user
 public | orders    | table | migration_user
(2 rows)
```

### Option B: Using Local psql (if installed)
```powershell
psql -h localhost -U migration_user -d source_db -c "\dt"
```

### View table details:
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "\d customers"
docker-compose exec postgres psql -U migration_user -d source_db -c "\d orders"
```

### View sample data:
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "SELECT * FROM customers;"
docker-compose exec postgres psql -U migration_user -d source_db -c "SELECT * FROM orders;"
```

## Step 3: Install Python Dependencies

```powershell
pip install -r requirements.txt
```

Additional required packages:
```powershell
pip install sqlalchemy psycopg2-binary pyyaml
```

## Step 4: Run the Migration Test

Execute the test migration script:

```powershell
python test_migration.py
```

This script will:
1. **Extract** schema from PostgreSQL container
2. **Generate** DDL statements for MySQL target
3. **Output** migration_output.json with execution order

**Expected output:**
```
============================================================
Database Migration Engine - Test Run
============================================================

Source Database: PostgreSQL
Source URL: postgresql://migration_user:migration_pass@localhost:5432/source_db
Target Type: MySQL

============================================================

[1/3] Extracting schema from source database...
✓ Schema extraction completed

[2/3] Generating DDL for target database (MySQL)...

------------------------------------------------------------
Generated DDL Statements:
------------------------------------------------------------

CREATE TABLE `customers` (
    `customer_id` INT AUTO_INCREMENT PRIMARY KEY,
    `customer_name` VARCHAR(100) NOT NULL,
    `email` VARCHAR(100) UNIQUE NOT NULL,
    ...
);

------------------------------------------------------------
✓ DDL generation completed

[3/3] Saving migration output...
✓ Output saved to migration_output.json

============================================================
Migration Test Summary:
============================================================
Tables Migrated: 2
Total DDL Statements: 4
Execution Order: ['customers', 'orders']

✓ Test completed successfully!
============================================================
```

## Step 5: Check Migration Output

The `migration_output.json` file will contain:

```json
{
  "ddl_statements": [
    "CREATE TABLE `customers` (...)",
    "CREATE INDEX ... ON `customers`(...)",
    "CREATE TABLE `orders` (...)",
    "CREATE INDEX ... ON `orders`(...)"
  ],
  "execution_order": ["customers", "orders"],
  "schema_metadata": {
    "tables": [
      {
        "name": "customers",
        "columns": [...],
        "primary_key": "customer_id",
        "indexes": [...]
      },
      {
        "name": "orders",
        "columns": [...],
        "foreign_keys": [
          {
            "column": "customer_id",
            "references": "customers.customer_id"
          }
        ]
      }
    ]
  }
}
```

## Testing Different Target Databases

### Generate DDL for Oracle:
```powershell
python run_migration.py `
  --source "postgresql://migration_user:migration_pass@localhost:5432/source_db" `
  --source-type postgres `
  --target-type oracle `
  --output migration_oracle.json
```

### Generate DDL for SQL Server:
```powershell
python run_migration.py `
  --source "postgresql://migration_user:migration_pass@localhost:5432/source_db" `
  --source-type postgres `
  --target-type mssql `
  --output migration_mssql.json
```

### Generate DDL for PostgreSQL:
```powershell
python run_migration.py `
  --source "postgresql://migration_user:migration_pass@localhost:5432/source_db" `
  --source-type postgres `
  --target-type postgres `
  --output migration_postgres.json
```

## Troubleshooting

### Container won't start
```powershell
docker-compose logs postgres
```

### Connection refused error
```
1. Check if container is running:
   docker-compose ps
   
2. Check logs:
   docker-compose logs postgres
   
3. Restart container:
   docker-compose restart postgres
   docker-compose logs postgres
```

### Database not initialized
```powershell
# Recreate container
docker-compose down -v
docker-compose up -d
```

### psql command not found
Install PostgreSQL client tools:
- **Windows**: Download from https://www.postgresql.org/download/windows/
- Or use docker-compose to run psql inside container

### Migration script errors

**Error: "could not connect to database"**
- Ensure container is healthy: `docker-compose logs postgres`
- Check connection URL in test_migration.py

**Error: "sqlalchemy not installed"**
```powershell
pip install sqlalchemy psycopg2-binary pyyaml
```

## Cleanup

Stop and remove containers:
```powershell
docker-compose down
```

Remove volumes (deletes database data):
```powershell
docker-compose down -v
```

## Next Steps

1. **Modify Tables**: Edit `init_db.sql` to test with different schemas
2. **Test Data Loading**: See `docs/DATA_LOADING_GUIDE.md`
3. **Production Setup**: See `docs/HANDOFF_GUIDE.md`
4. **Custom Mappings**: Modify files in `canonical_form/rules/` for specific transformations
