"""PostgreSQL 占位符转换。"""

from app.core.db import to_pg_sql, to_sqlite_sql


def test_replaces_percent_s_with_numbered_params():
    sql = to_pg_sql("SELECT * FROM users WHERE id = %s AND openid = %s")
    assert sql == "SELECT * FROM users WHERE id = $1 AND openid = $2"


def test_rewrites_mysql_curdate():
    sql = to_pg_sql("SELECT COUNT(*) FROM logs WHERE created_at >= CURDATE()")
    assert "CURRENT_DATE" in sql
    assert "CURDATE()" not in sql
