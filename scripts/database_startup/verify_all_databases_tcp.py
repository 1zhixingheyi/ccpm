#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全数据库连接验证脚本 (TCP优先版)
=================================

用途: 启动后验证四层存储连接；ClickHouse 优先使用 TCP；
适配 Windows + WSL2 镜像网络（127.0.0.1 直连），必要时降级 HTTP。
"""

import sys
import time
import json
from pathlib import Path
from typing import Dict, Any
from datetime import datetime


project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))


def verify_redis() -> Dict[str, Any]:
    start = time.time()
    try:
        import redis
        from config.configuration_manager import get_redis_config
        cfg = get_redis_config()
        r = redis.Redis(
            host=cfg.get('host', 'localhost'),
            port=int(cfg.get('port', 6379)),
            db=int(cfg.get('db', 0)),
            password=cfg.get('password') or None,
            socket_timeout=float(cfg.get('socket_timeout', 2)),
            socket_connect_timeout=float(cfg.get('connection_timeout', 2)),
            decode_responses=True,
        )
        pong = r.ping()
        # 功能测试
        r.set('health_check_test', 'ok', ex=10)
        ok = r.get('health_check_test') == 'ok'
        r.delete('health_check_test')
        rt = (time.time() - start) * 1000
        if pong and ok:
            return {'status': 'success', 'response_time': rt, 'error': None}
        return {'status': 'failed', 'response_time': rt, 'error': 'PING或读写失败'}
    except Exception as e:
        rt = (time.time() - start) * 1000
        return {'status': 'failed', 'response_time': rt, 'error': str(e)}


def verify_clickhouse_tcp_first() -> Dict[str, Any]:
    start = time.time()
    try:
        from config.configuration_manager import get_clickhouse_config
        cfg = get_clickhouse_config()

        # 1) TCP优先：clickhouse-driver
        try:
            from clickhouse_driver import Client as CHClient
            client = CHClient(
                host=cfg.get('host', '127.0.0.1'),
                port=int(cfg.get('tcp_port', 9000)),
                user=cfg.get('user', 'default'),
                password=cfg.get('password', ''),
                connect_timeout=5,
            )
            _ = client.execute('SELECT version(), now()')
            db = cfg.get('database', 'default')
            table_count = client.execute(
                'SELECT count() FROM system.tables WHERE database=%(db)s', params={'db': db}
            )[0][0]
            rt = (time.time() - start) * 1000
            return {'status': 'success', 'response_time': rt, 'error': None, 'extra': f'TCP, {db} 表数: {table_count}'}
        except ImportError:
            pass

        # 2) HTTP 备用：requests
        try:
            import requests
            url = f"http://{cfg.get('host', '127.0.0.1')}:{int(cfg.get('port', 8123))}/"
            auth = (cfg.get('user', 'default'), cfg.get('password', ''))
            resp = requests.post(url, auth=auth, data='SELECT version(), now()', timeout=5,
                                 headers={'Content-Type': 'text/plain'})
            resp.raise_for_status()
            db = cfg.get('database', 'default')
            db_resp = requests.post(url, auth=auth,
                                    data=f"SELECT count() FROM system.tables WHERE database='{db}'",
                                    timeout=5)
            table_count = int(db_resp.text.strip()) if db_resp.status_code == 200 else 0
            rt = (time.time() - start) * 1000
            return {'status': 'success', 'response_time': rt, 'error': None, 'extra': f'HTTP, {db} 表数: {table_count}'}
        except Exception as http_err:
            rt = (time.time() - start) * 1000
            return {'status': 'failed', 'response_time': rt, 'error': f'HTTP失败: {str(http_err)}'}
    except Exception as e:
        rt = (time.time() - start) * 1000
        return {'status': 'failed', 'response_time': rt, 'error': str(e)}


def verify_mysql() -> Dict[str, Any]:
    start = time.time()
    try:
        from config.configuration_manager import get_mysql_config
        cfg = get_mysql_config()
        import pymysql
        conn = pymysql.connect(host=cfg['host'], port=int(cfg['port']), user=cfg['user'],
                               password=cfg['password'], database=cfg['database'], connect_timeout=5,
                               charset='utf8mb4')
        with conn.cursor() as c:
            c.execute('SELECT VERSION()')
            _ = c.fetchone()
        conn.close()
        rt = (time.time() - start) * 1000
        return {'status': 'success', 'response_time': rt, 'error': None}
    except Exception as e:
        rt = (time.time() - start) * 1000
        return {'status': 'failed', 'response_time': rt, 'error': str(e)}


def verify_minio() -> Dict[str, Any]:
    start = time.time()
    try:
        from config.configuration_manager import get_minio_config
        cfg = get_minio_config()
        import requests
        url = f"http://{cfg['host']}:{int(cfg['port'])}/minio/health/live"
        r = requests.get(url, timeout=10)
        rt = (time.time() - start) * 1000
        if r.status_code == 200:
            return {'status': 'success', 'response_time': rt, 'error': None}
        return {'status': 'failed', 'response_time': rt, 'error': f'HTTP {r.status_code}'}
    except Exception as e:
        rt = (time.time() - start) * 1000
        return {'status': 'failed', 'response_time': rt, 'error': str(e)}


def main() -> int:
    print('=' * 60)
    print('🔍 四层存储架构连接验证 (TCP优先)')
    print('=' * 60)
    t0 = datetime.now()

    results = {
        'hot_redis': verify_redis(),
        'warm_clickhouse': verify_clickhouse_tcp_first(),
        'cool_mysql': verify_mysql(),
        'cold_minio': verify_minio(),
    }

    print('-' * 60)
    ok = 0
    for name, res in results.items():
        icon = '✅' if res['status'] == 'success' else '❌'
        extra = f" | {res.get('extra')}" if res.get('extra') else ''
        print(f"{icon} {name}: {res['status']} | {res['response_time']:.1f}ms{extra}{' | ' + res['error'] if res['error'] else ''}")
        ok += 1 if res['status'] == 'success' else 0

    print('-' * 60)
    print(f"完成时间: {t0.isoformat()} | 成功 {ok}/{len(results)}")

    # 保存结果
    out = Path(__file__).parent / 'verification_result_tcp.json'
    try:
        with open(out, 'w', encoding='utf-8') as f:
            json.dump({'time': datetime.now().isoformat(), 'results': results}, f, ensure_ascii=False, indent=2)
        print(f"📁 结果已保存: {out}")
    except Exception:
        pass

    return 0 if ok == len(results) else 1


if __name__ == '__main__':
    sys.exit(main())
