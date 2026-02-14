from tornado import autoreload
import tornado.ioloop
import tornado.web

from utls import urls
from config import HOST, PORT

def run_server():
    """启动服务"""
    app = tornado.web.Application(urls, autoreload=True, debug=True)
    app.listen(PORT)
    print(f"服务已启动. http://{HOST}:{PORT}")
    tornado.ioloop.IOLoop.current().start()


if __name__ == "__main__":
    run_server()
