import sqlite3
from typing import List, Optional
from pharma_agent.domain.models import DrugRecord
from pharma_agent.application.ports.repository_port import DrugRepositoryPort

class SQLiteDrugRepository(DrugRepositoryPort):
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._map = self._detectar_columnas()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _detectar_columnas(self) -> dict:
        conn = self._connect()
        cols = [r[1] for r in conn.execute("PRAGMA table_info(drogas)").fetchall()]
        conn.close()

        def pick(candidates, fallback):
            for kw in candidates:
                for c in cols:
                    if kw in c.lower():
                        return c
            return fallback

        first = cols[0] if cols else "producto"
        return {
            "droga": pick(["producto", "droga", "materia", "nombre"], first),
            "deposito": pick(["deposito", "depósito", "almacen", "almacén", "acta", "codigoetiqueta"], first),
            "solicitud": pick(["sa", "solicitud", "analisis", "análisis"], first),
            "estado": pick(["estado_solicitud_analisis", "estado", "soa_id_estado"], first),
            "vencimiento": pick(["fecha vencimiento sa", "fecha vencimiento lote", "venc"], first),
            "stock": pick(["stock_actual", "stock", "cantidad actual bultos"], first),
            "proveedor": pick(["proveedor", "fabricante"], first),
            "lote": pick(["lote"], first),
        }

    def _to_record(self, r) -> DrugRecord:
        return DrugRecord(
            droga=str(r[0] or ""),
            deposito=str(r[1] or ""),
            solicitud_analisis=str(r[2] or ""),
            estado_solicitud=str(r[3] or ""),
            vencimiento=str(r[4] or ""),
            stock=str(r[5] or ""),
            proveedor=str(r[6] or ""),
            lote=str(r[7] or ""),
        )

    def _select_sql(self, where_sql: str) -> str:
        m = self._map
        return f"""
            SELECT "{m['droga']}", "{m['deposito']}", "{m['solicitud']}", "{m['estado']}",
                   "{m['vencimiento']}", "{m['stock']}", "{m['proveedor']}", "{m['lote']}"
            FROM drogas
            WHERE {where_sql}
            LIMIT 15
        """

    def consultar_droga_en_deposito(self, droga: str, deposito: Optional[str] = None) -> List[DrugRecord]:
        m = self._map
        params = [f"%{droga.strip().lower()}%"]
        where = f'LOWER("{m["droga"]}") LIKE ?'
        if deposito:
            where += f' AND LOWER("{m["deposito"]}") LIKE ?'
            params.append(f"%{deposito.strip().lower()}%")
        conn = self._connect()
        rows = conn.execute(self._select_sql(where), params).fetchall()
        conn.close()
        return [self._to_record(r) for r in rows]

    def consultar_por_solicitud(self, solicitud_analisis: str) -> Optional[DrugRecord]:
        m = self._map
        sql = self._select_sql(f'LOWER("{m["solicitud"]}") LIKE ?').replace("LIMIT 15", "LIMIT 1")
        conn = self._connect()
        row = conn.execute(sql, (f"%{solicitud_analisis.strip().lower()}%",)).fetchone()
        conn.close()
        return self._to_record(row) if row else None

    def consultar_vencimientos(self, filtro_fecha: str, deposito: Optional[str] = None) -> List[DrugRecord]:
        m = self._map
        params = [f"%{filtro_fecha.strip().lower()}%"]
        where = f'LOWER("{m["vencimiento"]}") LIKE ?'
        if deposito:
            where += f' AND LOWER("{m["deposito"]}") LIKE ?'
            params.append(f"%{deposito.strip().lower()}%")
        conn = self._connect()
        rows = conn.execute(self._select_sql(where), params).fetchall()
        conn.close()
        return [self._to_record(r) for r in rows]

    def registrar_nota_auditoria(self, solicitud_analisis: str, nota: str, usuario: str = "QA") -> bool:
        conn = self._connect()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notas_auditoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                solicitud_analisis TEXT NOT NULL,
                nota TEXT NOT NULL,
                usuario TEXT NOT NULL,
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute(
            "INSERT INTO notas_auditoria (solicitud_analisis, nota, usuario) VALUES (?, ?, ?)",
            (solicitud_analisis, nota, usuario),
        )
        conn.commit()
        conn.close()
        return True
