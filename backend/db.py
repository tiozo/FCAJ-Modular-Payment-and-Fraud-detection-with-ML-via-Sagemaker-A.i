from cassandra.cluster import Cluster
from cassandra.auth import PlainTextAuthProvider
from datetime import datetime
import json
import os

class ScyllaDBLogger:
    def __init__(self, contact_points=None, port=9042, keyspace='temporal_logs'):
        if contact_points is None:
            scylla_host = os.getenv("SCYLLA_HOST", "127.0.0.1")
            contact_points = [scylla_host]
        self.cluster = Cluster(contact_points, port=port)
        self.session = self.cluster.connect()
        self.keyspace = keyspace
        self._setup_schema()
    
    def _setup_schema(self):
        self.session.execute(f"""
            CREATE KEYSPACE IF NOT EXISTS {self.keyspace}
            WITH replication = {{'class': 'SimpleStrategy', 'replication_factor': 1}}
        """)
        
        self.session.set_keyspace(self.keyspace)
        
        self.session.execute("""
            CREATE TABLE IF NOT EXISTS workflow_logs (
                trace_id text,
                timestamp timestamp,
                level text,
                service text,
                step text,
                message text,
                extra_data text,
                PRIMARY KEY (trace_id, timestamp)
            ) WITH CLUSTERING ORDER BY (timestamp DESC)
        """)
    
    def write_log(self, level: str, service: str, trace_id: str, step: str, message: str, extra_data: dict = None):
        log_entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "level": level,
            "service": service,
            "trace_id": trace_id,
            "step": step,
            "message": message,
            "extra_data": extra_data or {}
        }
        
        print(json.dumps(log_entry))
        
        self.session.execute("""
            INSERT INTO workflow_logs (trace_id, timestamp, level, service, step, message, extra_data)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            trace_id,
            datetime.utcnow(),
            level,
            service,
            step,
            message,
            json.dumps(extra_data or {})
        ))
    
    def close(self):
        self.cluster.shutdown()

_db_logger = None

def get_logger():
    global _db_logger
    if _db_logger is None:
        _db_logger = ScyllaDBLogger()
    return _db_logger
