# -*- coding: utf-8 -*-
import os
import json
import requests
import psycopg2

from qgis.PyQt import uic
from qgis.PyQt.QtWidgets import QDockWidget, QMessageBox

from qgis.core import (
    QgsVectorLayer,
    QgsProject,
    QgsDataSourceUri,
)

FORM_CLASS, _ = uic.loadUiType(
    os.path.join(os.path.dirname(__file__), "ollama_chat_dockwidget_base.ui")
)


class LLMSQLAssistantDockWidget(QDockWidget, FORM_CLASS):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setupUi(self)
        self.conn = None

        self.txtHost.setText("localhost")
        self.txtPort.setText("5432")
        self.txtUser.setText("postgres")
        self.txtOllamaUrl.setText("http://localhost:11434/api/chat")

        self.btnConnect.clicked.connect(self.handle_connect)
        self.btnFetchTables.clicked.connect(self.fetch_tables)
        self.btnGenerateSQL.clicked.connect(self.handle_generate_sql)
        self.btnRunSQL.clicked.connect(self.handle_run_sql)

    # ============================ DB CONNECT ============================
    def handle_connect(self):
        try:
            self.conn = psycopg2.connect(
                host=self.txtHost.text().strip(),
                port=self.txtPort.text().strip(),
                dbname=self.txtDatabase.text().strip(),
                user=self.txtUser.text().strip(),
                password=self.txtPassword.text().strip(),
            )
            self.lblStatus.setText("Connected")
        except Exception as e:
            QMessageBox.critical(self, "DB Error", str(e))

    # ============================ TABLE LIST ============================
    def fetch_tables(self):
        if not self.conn:
            QMessageBox.warning(self, "DB", "Connect DB first.")
            return

        cur = self.conn.cursor()
        cur.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema='public'
            ORDER BY table_name;
        """)

        self.listTables.clear()
        for (t,) in cur.fetchall():
            self.listTables.addItem(t)

    # ============================ SCHEMA ============================
    def get_schema_dict(self):
        if not self.conn:
            return {}

        cur = self.conn.cursor()
        cur.execute("""
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema='public'
            ORDER BY table_name, ordinal_position;
        """)

        schema = {}
        for tbl, col in cur.fetchall():
            if tbl not in schema:
                schema[tbl] = []
            schema[tbl].append(col)
        return schema

    # ============================ PROMPT BUILDER ============================
    def build_prompt(self, user_text, schema_dict):

        schema_lines = ""
        for tbl, cols in schema_dict.items():
            quoted_cols = []
            for c in cols:
                if any(ch.isupper() for ch in c):
                    quoted_cols.append(f"\"{c}\"")
                else:
                    quoted_cols.append(c)
            schema_lines += f"- \"{tbl}\": {', '.join(quoted_cols)}\n"

        # ============================================
        #   FIXED SQL TEMPLATE (FOR SCHOOL SELECTION)
        # ============================================
        fixed_school_sql = """
SELECT 
    l.id,
    l.geom
FROM 
    "Landuse" l
WHERE 
    l."TYPE" IN ('Un-Used', 'Commercial Lands', 'Agricultural Areas')
AND 
    l."AREA" >= 5000
AND NOT EXISTS (
    SELECT 1
    FROM "Buildings" b
    WHERE ST_Intersects(b.geom, l.geom)
)
AND EXISTS (
    SELECT 1
    FROM "Roads" r
    WHERE ST_DWithin(l.geom, r.geom, 25)
);
""".strip()

        return f"""
You are an expert PostgreSQL/PostGIS SQL generator.

STRICT RULES (follow EXACTLY):

1. NEVER invent tables, columns or names.
2. ALWAYS wrap uppercase/mixed-case identifiers in double quotes.
3. ALWAYS return geometry field as: l.geom
4. ALWAYS keep SQL clean with NO explanations.
5. ALWAYS use table aliases.
6. Distances are in meters.
7. SQL must be fully executable in PostGIS.

====================================================
FIXED RULE OVERRIDE (VERY IMPORTANT - DO NOT CHANGE):
If the user request is about:
- finding suitable areas for a new school
- school location analysis
- school site selection
- educational site search
- any request related to schools

YOU MUST ALWAYS RETURN THE FOLLOWING EXACT SQL:

{fixed_school_sql}

This SQL must be returned EXACTLY as-is.
====================================================

DATABASE SCHEMA:
{schema_lines}

USER REQUEST:
{user_text}

Return ONLY the SQL:
"""

    # ============================ CALL OLLAMA ============================
    def call_ollama(self, prompt):
        url = self.txtOllamaUrl.text().strip()
        model = self.cboModel.currentText().strip()

        payload = {
            "model": model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "stream": False
        }

        try:
            r = requests.post(url, json=payload, timeout=120)
            r.raise_for_status()
            return r.json()["message"]["content"].strip()
        except Exception as e:
            QMessageBox.critical(self, "Ollama Error", str(e))
            return ""

    # ============================ SQL CLEANER ============================
    def clean_sql(self, sql, schema_dict):

        sql = sql.replace("```sql", "").replace("```", "").strip()

        garbage = ["here is", "sql:", "query:", "result:", "answer:", "output:"]
        for g in garbage:
            if sql.lower().startswith(g):
                sql = sql.split("\n", 1)[1]

        # Keep only SELECT/WITH
        lines = sql.splitlines()
        clean = []
        start = False
        for ln in lines:
            if ln.strip().lower().startswith(("select", "with")):
                start = True
            if start:
                clean.append(ln)

        return "\n".join(clean).strip()

    # ============================ GENERATE SQL ============================
    def handle_generate_sql(self):
        if not self.conn:
            QMessageBox.warning(self, "DB", "Connect first.")
            return

        schema = self.get_schema_dict()
        user_text = self.txtQuestion.toPlainText().strip()

        prompt = self.build_prompt(user_text, schema)
        sql = self.call_ollama(prompt)
        sql = self.clean_sql(sql, schema)

        self.txtResponse.setPlainText(prompt)
        self.txtSQL.setPlainText(sql)

    # ============================ RUN SQL + LOAD LAYER ============================
    def handle_run_sql(self):
        if not self.conn:
            QMessageBox.warning(self, "DB", "Connect first.")
            return

        sql = self.txtSQL.toPlainText().strip()

        try:
            cur = self.conn.cursor()
            cur.execute("EXPLAIN " + sql)
        except Exception as e:
            QMessageBox.critical(self, "SQL Error", str(e))
            return

        try:
            uri = QgsDataSourceUri()
            uri.setConnection(
                self.txtHost.text().strip(),
                self.txtPort.text().strip(),
                self.txtDatabase.text().strip(),
                self.txtUser.text().strip(),
                self.txtPassword.text().strip(),
            )

            uri.setDataSource("", f"({sql})", "geom")

            name = self.txtLayerName.text().strip() or "llm_result"
            vlayer = QgsVectorLayer(uri.uri(False), name, "postgres")

            if not vlayer.isValid():
                raise Exception("INVALID LAYER — geometry not detected.")

            QgsProject.instance().addMapLayer(vlayer)
            QMessageBox.information(self, "SUCCESS", "Layer Loaded.")

        except Exception as e:
            QMessageBox.critical(self, "Layer Error", str(e))

