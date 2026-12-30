import sqlite3
from typing import Optional

from pharma_agent.application.ports import DrugRepositoryPort
from pharma_agent.domain.models import DrugRecord


class SQLiteDrugRepository(DrugRepositoryPort):
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._columnas = self._detectar_columnas()

    def _connect(self):
        return sqlite3.connect(self.db_path)

    def _detectar_columnas(self) -> dict:
        conn = self._connect()
        cols = [r[1] for r in conn.execute("PRAGMA table_info(drogas)").fetchall()]
        conn.close()

        def find_col(keywords, default):
            for c in cols:
                cl = c.lower()
                if any(kw in cl for kw in keywords):
                    return c
            return default

        first = cols[0] if cols else "producto"
        return {
            "nombre": find_col(["producto", "droga", "materia", "nombre"], first),
            "analisis": find_col(["sa", "analisis", "análisis", "nro"], first),
            "vencimiento": find_col(["fecha vencimiento sa", "venc", "vto", "caduc"], first),
            "estado": find_col(["estado_solicitud_analisis", "estado", "aprob"], first),
            "deposito": find_col(["acta", "deposito", "depósito", "codigoetiqueta"], first),
            "stock": find_col(["stock_actual", "stock", "cantidad actual bultos"], first),
            "proveedor": find_col(["proveedor", "fabricante"], first),
        }

    def _row_to_record(self, row) -> DrugRecord:
        return DrugRecord(
            nombre_droga=str(row[0] or ""),
            numero_analisis=str(row[1] or ""),
            vencimiento=str(row[2] or ""),
            estado_aprobacion=str(row[3] or ""),
            deposito=str(row[4] or "N/D"),
            stock=str(row[5] or "N/D"),
            proveedor=str(row[6] or "N/D"),
        )

    def _select_sql(self, where_sql: str, limit: int = 10) -> str:
        c = self._columnas
        return f"""
            SELECT "{c['nombre']}", "{c['analisis']}", "{c['vencimiento']}", "{c['estado']}",
                   "{c['deposito']}", "{c['stock']}", "{c['proveedor']}"
            FROM drogas
            WHERE {where_sql}
            LIMIT {limit}
        """

    def buscar_por_nombre(self, nombre: str) -> list[DrugRecord]:
        c = self._columnas
        conn = self._connect()
        rows = conn.execute(
            self._select_sql(f'LOWER("{c["nombre"]}") LIKE ?', 10),
            (f"%{nombre.lower()}%",),
        ).fetchall()
        conn.close()
        return [self._row_to_record(r) for r in rows]

    def buscar_por_analisis(self, nro_analisis: str) -> DrugRecord | None:
        c = self._columnas
        conn = self._connect()
        row = conn.execute(
            self._select_sql(f'LOWER("{c["analisis"]}") LIKE ?', 1),
            (f"%{nro_analisis.lower()}%",),
        ).fetchone()
        conn.close()
        return self._row_to_record(row) if row else None

    def buscar_por_vencimiento(self, fecha_o_mes: str) -> list[DrugRecord]:
        c = self._columnas
        conn = self._connect()
        rows = conn.execute(
            self._select_sql(f'LOWER("{c["vencimiento"]}") LIKE ?', 15),
            (f"%{fecha_o_mes.lower()}%",),
        ).fetchall()
        conn.close()
        return [self._row_to_record(r) for r in rows]

    def buscar_por_deposito(self, droga: str, deposito: Optional[str] = None) -> list[DrugRecord]:
        c = self._columnas
        conn = self._connect()
        params = [f"%{droga.lower()}%"]
        where = f'LOWER("{c["nombre"]}") LIKE ?'
        if deposito:
            where += f' AND LOWER("{c["deposito"]}") LIKE ?'
            params.append(f"%{deposito.lower()}%")
        rows = conn.execute(self._select_sql(where, 10), tuple(params)).fetchall()
        conn.close()
        return [self._row_to_record(r) for r in rows]

    def registrar_nota_auditoria(self, nro_analisis: str, nota: str, usuario: str = "qa_hitl") -> bool:
        conn = self._connect()
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notas_auditoria (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nro_analisis TEXT NOT NULL,
                nota TEXT NOT NULL,
                usuario TEXT NOT NULL DEFAULT 'sistema',
                fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.execute(
            "INSERT INTO notas_auditoria (nro_analisis, nota, usuario) VALUES (?, ?, ?)",
            (nro_analisis, nota, usuario),
        )
        conn.commit()
        conn.close()
        return True
