import redis.asyncio as redis

from  app.config.setting import  settings


class RedisService:
    def __init__(self):
        # 获取redis的异步连接
        self.redis = redis.from_url(
            settings.redis_url,
            decode_responses=True,
            protocol=2,
        )


    def _status_key(self, research_id: str):
        return f"research:{research_id}"

    # 修改指定的research_id的状态
    async def set_status(self, research_id: str, status: str):
        key = self._status_key(research_id)
        await self.redis.set(
            key,
            status,
            ex=86400
        )
    # 获取指定的research_id的状态
    async def get_status(self, research_id: str):
        key = self._status_key(research_id)
        return await self.redis.get(key)

    # 删除指定的科研的status信息
    async def delete_status(self, research_id: str):
        key = self._status_key(research_id)
        await self.redis.delete(key)

    # 关闭redis的连接
    async def close(self):
        await self.redis.close()
