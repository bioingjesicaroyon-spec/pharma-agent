import os
import sqlite3
import pandas as pd

BASE = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
xlsx_path = os.getenv("XLSX_PATH", os.path.join(BASE, "data/RELEVAMIENTO_DROGAS.xlsx"))
db_path = os.getenv("DB_PATH", os.path.join(BASE, "data/datos.db"))

df = pd.read_excel(xlsx_path)
df.columns = [str(c).strip().lower() for c in df.columns]

conn = sqlite3.connect(db_path)
df.to_sql("drogas", conn, if_exists="replace", index=False)
conn.execute("""
CREATE TABLE IF NOT EXISTS notas_auditoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nro_analisis TEXT NOT NULL,
    nota TEXT NOT NULL,
    usuario TEXT NOT NULL DEFAULT 'sistema',
    fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
)
""")
conn.commit()
conn.close()
print(f"SQLite listo: {db_path} ({len(df)} filas)")
