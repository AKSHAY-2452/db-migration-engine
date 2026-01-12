# Quick Start Checklist - Docker & Migration Test

## ✅ Quick Reference

### 1️⃣ Start Docker Container (1 minute)
```powershell
cd c:\Users\user\Desktop\DB_Migration_Engine
docker-compose up -d
```

### 2️⃣ Wait for Database Ready (2 minutes)
```powershell
docker-compose logs postgres
# Watch for: "database system is ready to accept connections"
```

### 3️⃣ Verify Tables Created (1 minute)
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "\dt"
```

Should show:
- customers table
- orders table

### 4️⃣ Install Dependencies (2 minutes)
```powershell
pip install -r requirements.txt
pip install sqlalchemy psycopg2-binary pyyaml
```

### 5️⃣ Run Migration Test (< 1 minute)
```powershell
python test_migration.py
```

### 6️⃣ Check Output (1 minute)
```powershell
# View the generated DDL and execution order
type migration_output.json | more
```

---

## Files Created for You

| File | Purpose |
|------|---------|
| `docker-compose.yml` | PostgreSQL container configuration |
| `init_db.sql` | SQL script to create sample tables |
| `test_migration.py` | Test script to run migration |
| `DOCKER_SETUP_GUIDE.md` | Detailed setup guide |
| `QUICK_START_CHECKLIST.md` | This file |

---

## Common Commands

### View Database Tables
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "\dt"
```

### View Table Columns
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "\d customers"
docker-compose exec postgres psql -U migration_user -d source_db -c "\d orders"
```

### View Sample Data
```powershell
docker-compose exec postgres psql -U migration_user -d source_db -c "SELECT * FROM customers;"
docker-compose exec postgres psql -U migration_user -d source_db -c "SELECT * FROM orders;"
```

### Run Migration to Different Target DB
```powershell
# MySQL
python test_migration.py

# Oracle
python run_migration.py --source "postgresql://migration_user:migration_pass@localhost:5432/source_db" --source-type postgres --target-type oracle --output migration_oracle.json

# SQL Server
python run_migration.py --source "postgresql://migration_user:migration_pass@localhost:5432/source_db" --source-type postgres --target-type mssql --output migration_mssql.json
```

### Stop Container
```powershell
docker-compose down
```

### Stop & Remove Data
```powershell
docker-compose down -v
```

### View Container Logs
```powershell
docker-compose logs postgres
docker-compose logs postgres -f  # Follow logs in real-time
```

---

## Estimated Total Time

- **Setup**: ~5-10 minutes
- **First migration run**: < 1 minute
- **Total**: ~10 minutes to see working DDL generation

---

## Expected Results After Running test_migration.py

You should see:
1. ✓ Schema extraction from PostgreSQL
2. ✓ DDL statements generated for MySQL
3. ✓ Migration output saved to `migration_output.json`
4. ✓ Execution order showing proper table dependency handling
   - `customers` before `orders` (due to foreign key)

---

## What's Being Tested

**Source Tables (PostgreSQL):**
- `customers` table with 3 sample records
- `orders` table with 4 sample records
- Foreign key constraint: orders.customer_id → customers.customer_id

**Output:**
- MySQL-compatible DDL statements
- Proper execution order respecting foreign keys
- Schema metadata in JSON format

---

## Next Steps (After Successful Test)

1. **Modify `init_db.sql`** to test with more complex schemas
2. **Run migrations to other targets** (Oracle, SQL Server, PostgreSQL)
3. **Implement data loading** using the migration output
4. **Integrate with production** using `docs/HANDOFF_GUIDE.md`

---

## Help & Troubleshooting

See **DOCKER_SETUP_GUIDE.md** for detailed troubleshooting steps.

Common issues:
- Container won't start → Check Docker is running
- Connection refused → Wait for health check to pass
- Tables not found → Run `docker-compose down -v && docker-compose up -d`
- Missing Python packages → Run `pip install -r requirements.txt`
