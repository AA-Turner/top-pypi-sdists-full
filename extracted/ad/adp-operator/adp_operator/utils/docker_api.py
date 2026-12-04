import docker
from typing import List, Dict, Any, Optional
import json
from datetime import datetime, timedelta
import time


def get_containers_simple() -> List[Dict]:
    """最简单的获取容器列表方法"""
    try:
        # 连接到Docker守护进程
        # 默认连接: unix://var/run/docker.sock (Linux/macOS)
        #         npipe:////./pipe/docker_engine (Windows)
        client = docker.from_env()

        # 列出所有容器（包括停止的）
        containers = client.containers.list(all=True)

        result = []
        for container in containers:
            container_info = {
                'id': container.short_id,
                'name': container.name,
                'image': container.image.tags[0] if container.image.tags else container.image.id,
                'status': container.status,
                'state': container.attrs.get('State', {}).get('Status', 'unknown'),
                'created': container.attrs.get('Created', ''),
                'ports': container.attrs.get('NetworkSettings', {}).get('Ports', {}),
                'command': container.attrs.get('Config', {}).get('Cmd', []),
                'labels': container.attrs.get('Config', {}).get('Labels', {})
            }
            result.append(container_info)

        print(f"✅ 找到 {len(result)} 个容器")
        return result

    except docker.errors.DockerException as e:
        print(f"❌ Docker连接错误: {e}")
        return []
    except Exception as e:
        print(f"❌ 获取容器列表失败: {e}")
        return []


if __name__ == '__main__':
    print(get_containers_simple())
