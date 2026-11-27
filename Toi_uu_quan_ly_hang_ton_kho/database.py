# Quản lý cơ sở dữ liệu SQLite.
import sqlite3, random
from datetime import date, timedelta
DB_NAME="inventory.db"
def get_connection():
    conn=sqlite3.connect(DB_NAME); conn.row_factory=sqlite3.Row; return conn
def init_db():
    conn=get_connection(); c=conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE NOT NULL,stock INTEGER NOT NULL,unit_cost REAL NOT NULL,order_cost REAL NOT NULL,holding_cost REAL NOT NULL,priority REAL NOT NULL)""")
    c.execute("""CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY AUTOINCREMENT,product_id INTEGER NOT NULL,sale_date TEXT NOT NULL,quantity INTEGER NOT NULL,FOREIGN KEY(product_id) REFERENCES products(id))""")
    c.execute("""CREATE TABLE IF NOT EXISTS optimization_runs(id INTEGER PRIMARY KEY AUTOINCREMENT,created_at TEXT,budget REAL,total_cost REAL,note TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS hyperparameter_trials(id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT NOT NULL, product_id INTEGER NOT NULL, product_name TEXT NOT NULL, n_estimators INTEGER NOT NULL, max_depth TEXT NOT NULL, min_samples_split INTEGER NOT NULL, min_samples_leaf INTEGER NOT NULL, mae REAL NOT NULL, rmse REAL NOT NULL, mape REAL, runtime REAL NOT NULL, baseline_mean_mae REAL, baseline_naive_mae REAL, train_rows INTEGER, test_rows INTEGER)""")
    c.execute("""CREATE TABLE IF NOT EXISTS optimization_items(id INTEGER PRIMARY KEY AUTOINCREMENT,run_id INTEGER,product_id INTEGER,forecast_monthly REAL,eoq REAL,shortage INTEGER,recommended_order INTEGER,estimated_purchase_cost REAL)""")
    if c.execute("SELECT COUNT(*) FROM products").fetchone()[0]==0:
        samples=[("Gạo ST25 5kg",35,145000,45000,2500,1.2),("Dầu ăn 1 lít",22,52000,35000,1200,1),("Nước mắm 500ml",18,38000,30000,900,1.1),("Mì gói thùng",50,98000,40000,1800,.9),("Đường 1kg",15,26000,25000,700,1)]
        c.executemany("INSERT INTO products(name,stock,unit_cost,order_cost,holding_cost,priority) VALUES(?,?,?,?,?,?)",samples)
        ids=[r[0] for r in c.execute("SELECT id FROM products").fetchall()]
        random.seed(42); today=date.today(); bases=[28,20,17,42,14]
        for i,pid in enumerate(ids):
            for offset in range(18,0,-1):
                d=(today.replace(day=1)-timedelta(days=offset*30)).replace(day=1)
                q=max(1,int(bases[i]+(18-offset)*(.25+i*.04)+(3 if d.month in [1,2,6,12] else 0)+random.randint(-5,5)))
                c.execute("INSERT INTO sales(product_id,sale_date,quantity) VALUES(?,?,?)",(pid,d.replace(day=15).isoformat(),q))
    conn.commit(); conn.close()
def query_all(sql,params=()):
    conn=get_connection(); rows=conn.execute(sql,params).fetchall(); conn.close(); return rows
def execute(sql,params=()):
    conn=get_connection(); cur=conn.execute(sql,params); conn.commit(); value=cur.lastrowid; conn.close(); return value
