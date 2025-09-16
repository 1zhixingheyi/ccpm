#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
楠岃瘉鍥涘眰瀛樺偍鐨勬渶灏忓啓鍏ワ紙骞傜瓑銆侀潪渚靛叆锛?
- HOT (Redis): SET mvp:ping <ts>
- WARM (ClickHouse): CREATE TABLE IF NOT EXISTS default.mvp_ping(s String) ENGINE=Memory; INSERT
- COOL (MySQL): CREATE DATABASE IF NOT EXISTS lianghua_mysql; CREATE TABLE IF NOT EXISTS mvp_ping(s VARCHAR(64)); INSERT
- COLD (MinIO): 鍒涘缓 bucket mvp-ping锛堝涓嶅瓨鍦級锛屼笂浼犱竴涓皬瀵硅薄 mvp.txt

渚濊禆锛堝彲閫夊畨瑁咃級:
  pip install redis pymysql clickhouse-driver minio

鏈嶅姟鏈惎鍔ㄦ垨椹卞姩鏈畨瑁呮椂锛岃剼鏈細鎵撳嵃娓呮櫚鎻愮ず骞剁户缁紝涓嶆姏鍑哄紓甯搞€?
杩愯:
  python scripts/verify_write_all_layers.py
"""

import json
from datetime import datetime

try:
    from config import configuration_manager as cfg
except Exception:
    cfg = None


def ok(msg, extra=None):
    try:
        detail = json.dumps(extra, ensure_ascii=False) if extra else ""
    except Exception:
        detail = str(extra) if extra else ""
    print("[OK]", msg, detail)


def warn(msg, extra=None):
    print("[WARN]", msg, (extra or ""))


def err(msg, extra=None):
    print("[ERR]", msg, (extra or ""))


def write_redis():
    try:
        import redis
    except Exception:
        warn("Redis 椹卞姩鏈畨瑁?(pip install redis)")
        return
    conf = cfg.get_redis_config() if cfg else {}
    host = getattr(conf, "host", conf.get("host", "localhost"))
    port = int(getattr(conf, "port", conf.get("port", 6379)))
    pwd = getattr(conf, "password", conf.get("password", None))
    try:
        r = redis.Redis(host=host, port=port, password=pwd, decode_responses=True, socket_connect_timeout=1)
        key = "mvp:ping"
        val = datetime.now().isoformat()
        r.set(key, val)
        got = r.get(key)
        ok("Redis 鍐欏叆鎴愬姛", {"key": key, "val": got})
    except Exception as e:
        err("Redis 鍐欏叆澶辫触", str(e))


def write_clickhouse():
    try:
        from clickhouse_driver import Client
    except Exception:
        warn("ClickHouse 椹卞姩鏈畨瑁?(pip install clickhouse-driver)")
        return
    conf = cfg.get_clickhouse_config() if cfg else {}
    host = getattr(conf, "host", conf.get("host", "127.0.0.1"))
    tcp_port = int(getattr(conf, "tcp_port", conf.get("tcp_port", 9000)))
    user = getattr(conf, "user", conf.get("user", "default"))
    password = getattr(conf, "password", conf.get("password", ""))
    try:
        client = Client(host=host, port=tcp_port, user=user, password=password, connect_timeout=1)
        client.execute("CREATE TABLE IF NOT EXISTS default.mvp_ping (s String) ENGINE=Memory")
        val = datetime.now().isoformat()
        client.execute("INSERT INTO default.mvp_ping VALUES", [(val,)])
        got = client.execute("SELECT count() FROM default.mvp_ping")
        ok("ClickHouse 鍐欏叆鎴愬姛", {"rows_in_table": got[0][0] if got else 0})
    except Exception as e:
        # TCP 失败时，尝试 HTTP 写入
        try:
            import requests
            http_port = int(getattr(conf, "port", conf.get("port", 8123)))
            url = f"http://{host}:{http_port}/?query="
            requests.get(url + requests.utils.quote("CREATE TABLE IF NOT EXISTS default.mvp_ping (s String) ENGINE=Memory"), timeout=1)
            val = datetime.now().isoformat()
            requests.get(url + requests.utils.quote(f"INSERT INTO default.mvp_ping VALUES ('{val}')"), timeout=1)
            r = requests.get(url + requests.utils.quote("SELECT count() FROM default.mvp_ping"), timeout=1)
            rows = int((r.text or '0').strip()) if r.ok else 'unknown'
            ok("ClickHouse(HTTP) 写入成功", {"rows_in_table": rows})
        except Exception as ee:
            err("ClickHouse 写入失败", f"TCP:{e} HTTP:{ee}")


def write_mysql():
    try:
        import pymysql
    except Exception:
        warn("MySQL 椹卞姩鏈畨瑁?(pip install pymysql)")
        return
    conf = cfg.get_mysql_config() if cfg else {}
    host = getattr(conf, "host", conf.get("host", "localhost"))
    port = int(getattr(conf, "port", conf.get("port", 3306)))
    user = getattr(conf, "user", conf.get("user", "root"))
    pwd = getattr(conf, "password", conf.get("password", ""))
    db = getattr(conf, "database", conf.get("database", "lianghua_mysql"))
    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=pwd, database=db, connect_timeout=1)
    except Exception:
        # 灏濊瘯鏃犳暟鎹簱杩炴帴锛屽垱寤哄悗鍐嶈繛
        try:
            conn0 = pymysql.connect(host=host, port=port, user=user, password=pwd, connect_timeout=1)
            with conn0.cursor() as cur:
                cur.execute(f"CREATE DATABASE IF NOT EXISTS {db} CHARACTER SET utf8mb4")
            conn0.close()
            conn = pymysql.connect(host=host, port=port, user=user, password=pwd, database=db, connect_timeout=1)
        except Exception as e:
            err("MySQL 杩炴帴澶辫触", str(e))
            return
    try:
        with conn.cursor() as cur:
            cur.execute("CREATE TABLE IF NOT EXISTS mvp_ping (s VARCHAR(64))")
            val = datetime.now().isoformat()
            cur.execute("INSERT INTO mvp_ping(s) VALUES (%s)", (val,))
        conn.commit()
        ok("MySQL 鍐欏叆鎴愬姛", {"database": db, "table": "mvp_ping"})
    except Exception as e:
        err("MySQL 鍐欏叆澶辫触", str(e))
    finally:
        try:
            conn.close()
        except Exception:
            pass


def write_minio():
    try:
        from minio import Minio
    except Exception:
        warn("MinIO 椹卞姩鏈畨瑁?(pip install minio)")
        return
    conf = cfg.get_minio_config() if cfg else {}
    host = getattr(conf, "host", conf.get("host", "localhost"))
    # 优先使用配置端口，若失败回退到 9000（minio.exe 默认）
    port = int(getattr(conf, "port", conf.get("port", 9001)))
    access_key = getattr(conf, "access_key", conf.get("access_key", ""))
    secret_key = getattr(conf, "secret_key", conf.get("secret_key", ""))
    bucket = "mvp-ping"
    try:
        client = None
        endpoint_ok = None
        for p in [port] + ([9000] if port != 9000 else []):
            try:
                ep = f"{host}:{p}"
                c = Minio(ep, access_key=access_key, secret_key=secret_key, secure=False)
                _ = c.list_buckets()
                client = c
                endpoint_ok = ep
                break
            except Exception:
                continue
        if client is None:
            raise RuntimeError("MinIO endpoint not reachable on 9001/9000")
        if not client.bucket_exists(bucket):
            client.make_bucket(bucket)
        content = datetime.now().isoformat().encode("utf-8")
        from io import BytesIO
        client.put_object(bucket, "mvp.txt", BytesIO(content), length=len(content))
        ok("MinIO 鍐欏叆鎴愬姛", {"endpoint": endpoint_ok, "bucket": bucket, "object": "mvp.txt"})
    except Exception as e:
        err("MinIO 鍐欏叆澶辫触", str(e))


if __name__ == "__main__":
    print("=== 鍥涘眰瀛樺偍鏈€灏忓啓鍏ラ獙璇?===")
    write_redis()
    write_clickhouse()
    write_mysql()
    write_minio()

