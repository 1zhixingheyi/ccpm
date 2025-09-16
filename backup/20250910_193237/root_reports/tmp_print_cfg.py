import json
from config.configuration_manager import get_redis_config, get_mysql_config, get_clickhouse_config, get_minio_config
print(json.dumps({'redis': get_redis_config(), 'mysql': get_mysql_config(), 'clickhouse': get_clickhouse_config(), 'minio': get_minio_config()}, ensure_ascii=False))
