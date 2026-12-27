"""Relational persistence with PostgreSQL production/demo profile and SQLite local fallback."""
import os,json,sqlite3,uuid
from pathlib import Path
from datetime import datetime,timezone
from contextlib import contextmanager
class Database:
    def __init__(self,url=None):
        self.url=url or os.getenv("DATABASE_URL","sqlite:///data/evacora.db");self.postgres=self.url.startswith(("postgres://","postgresql://"))
        if not self.postgres:
            self.path=self.url.removeprefix("sqlite:///");Path(self.path).parent.mkdir(parents=True,exist_ok=True)
    @contextmanager
    def conn(self):
        if self.postgres:
            import psycopg
            from psycopg.rows import dict_row
            with psycopg.connect(self.url,row_factory=dict_row) as c:yield c
        else:
            c=sqlite3.connect(self.path,timeout=30);c.row_factory=sqlite3.Row
            try:yield c;c.commit()
            except Exception:c.rollback();raise
            finally:c.close()
    def q(self,sql):return sql.replace("?", "%s") if self.postgres else sql
    def init(self):
        with self.conn() as c:
            c.execute("CREATE TABLE IF NOT EXISTS layouts (id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL)")
            c.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, layout_name TEXT NOT NULL, policy TEXT NOT NULL, seed BIGINT NOT NULL, success REAL NOT NULL, created_at TEXT NOT NULL, payload TEXT NOT NULL)")
            c.execute("CREATE INDEX IF NOT EXISTS ix_runs_created ON runs(created_at)")
            c.execute("CREATE TABLE IF NOT EXISTS experiments (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, payload TEXT NOT NULL)")
    @staticmethod
    def ident():return str(uuid.uuid4()),datetime.now(timezone.utc).isoformat()
    def save_layout(self,layout):
        id,now=self.ident()
        with self.conn() as c:c.execute(self.q("INSERT INTO layouts VALUES (?,?,?,?)"),(id,layout["name"],now,json.dumps(layout)))
        return id
    def layouts(self):
        with self.conn() as c:return [{"id":r["id"],"name":r["name"],"layout":json.loads(r["payload"])} for r in c.execute("SELECT * FROM layouts ORDER BY created_at DESC LIMIT 100").fetchall()]
    def save_run(self,data):
        id,now=self.ident();m=data["metrics"]
        with self.conn() as c:c.execute(self.q("INSERT INTO runs VALUES (?,?,?,?,?,?,?)"),(id,data["layout"]["name"],m["policy"],m["seed"],m["success_rate"],now,json.dumps(data)))
        return id
    def runs(self):
        with self.conn() as c:return [dict(r) for r in c.execute("SELECT id,layout_name,policy,seed,success,created_at FROM runs ORDER BY created_at DESC LIMIT 100").fetchall()]
    def run(self,id):
        with self.conn() as c:r=c.execute(self.q("SELECT payload FROM runs WHERE id=?"),(id,)).fetchone()
        return json.loads(r["payload"]) if r else None
    def save_experiment(self,data):
        id,now=self.ident()
        with self.conn() as c:c.execute(self.q("INSERT INTO experiments VALUES (?,?,?)"),(id,now,json.dumps(data)))
        return id
    def experiments(self):
        with self.conn() as c:return [{"id":r["id"],"created_at":r["created_at"],"summary":json.loads(r["payload"])["summary"]} for r in c.execute("SELECT * FROM experiments ORDER BY created_at DESC LIMIT 50").fetchall()]
    def experiment(self,id):
        with self.conn() as c:r=c.execute(self.q("SELECT payload FROM experiments WHERE id=?"),(id,)).fetchone()
        return json.loads(r["payload"]) if r else None
