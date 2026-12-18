"""
  作 者：lidy
  时 间：2026/9/3 14:21
  项目名：tsdpsdk
"""
import logging
from datetime import datetime

import redis

from tushare.subs.ts_subs import TsSubscribe
logging.basicConfig(level=logging.ERROR)


def test_tick():
    app = TsSubscribe(token='eeff3c34eea9f3bd89335af9b83f4c9a4bf49e61e1af8700c1b7c2bf')

    #  code 可以包含 * （通配符）
    @app.register(topic='HQ_STK_TICK', codes=["600967.SH"])
    def print_message(record):
        """
        订阅主题topic，并指定codes列表，在接收到topic的推送消息时，符合code条件，就会执行回调
        :param record:
        :return:
        """
        print('用户定义业务代码输出 %s, %s' % (datetime.now(), str(record)))

    app.run()


def test_redis_sub():
    import json
    from redis import Redis
    rs = redis.from_url("redis://10.255.255.28:6382")
    ps = rs.pubsub()
    ps.subscribe("HQ_STK_TICK:600000.SH")
    for i in ps.listen():
        if i['type'] == "message":
            d = json.loads(i['data'])
            t1 = datetime.strptime(d[2], "%Y-%m-%d %H:%M:%S")
            t2 = datetime.now()
            print(t2, t1, (t2 - t1).seconds )
            if (t2 - t1).seconds >= 1:
                print("注意延时")



if __name__ == '__main__':
    test_tick()
    # test_redis_sub()