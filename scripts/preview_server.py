"""
文件说明：静态预览服务脚本。
作用：用于本地启动简易 HTTP 服务，预览构建后的前端页面文件。
"""

import argparse  # 导入依赖模块或业务对象，供后续代码使用。
import json  # 导入依赖模块或业务对象，供后续代码使用。
from http import HTTPStatus  # 导入依赖模块或业务对象，供后续代码使用。
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer  # 导入依赖模块或业务对象，供后续代码使用。
from pathlib import Path  # 导入依赖模块或业务对象，供后续代码使用。
from urllib.error import HTTPError, URLError  # 导入依赖模块或业务对象，供后续代码使用。
from urllib.parse import urlsplit  # 导入依赖模块或业务对象，供后续代码使用。
from urllib.request import Request, urlopen  # 导入依赖模块或业务对象，供后续代码使用。


HOP_BY_HOP_HEADERS = { # 设置 HOP_BY_HOP_HEADERS，保存后续处理需要使用的值。
    "connection", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "keep-alive", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "proxy-authenticate", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "proxy-authorization", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "te", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "trailers", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "transfer-encoding", # 执行当前语句，完成该位置对应的数据处理或流程控制。
    "upgrade", # 执行当前语句，完成该位置对应的数据处理或流程控制。
}


class PreviewHandler(SimpleHTTPRequestHandler):  # 定义 PreviewHandler 类，用来描述数据模型、配置或业务对象。
    def __init__(self, *args, directory: str, api_base: str, index_file: Path, **kwargs):  # 定义 __init__ 函数，把这段可复用处理逻辑集中封装。
        self.api_base = api_base.rstrip("/") # 调用这行代码对应的处理能力，推进当前业务流程。
        self.index_file = index_file # 执行当前语句，完成该位置对应的数据处理或流程控制。
        super().__init__(*args, directory=directory, **kwargs) # 调用这行代码对应的处理能力，推进当前业务流程。

    def do_GET(self):  # 定义 do_GET 函数，把这段可复用处理逻辑集中封装。
        if self.path.startswith("/api/"):  # 判断 self.path.startswith("/api/")，决定是否进入这个处理分支。
            self._proxy_request() # 调用这行代码对应的处理能力，推进当前业务流程。
            return # 返回计算或组装后的结果，交给调用方继续使用。
        super().do_GET() # 调用这行代码对应的处理能力，推进当前业务流程。

    def do_POST(self):  # 定义 do_POST 函数，把这段可复用处理逻辑集中封装。
        self._proxy_request() # 调用这行代码对应的处理能力，推进当前业务流程。

    def do_PUT(self):  # 定义 do_PUT 函数，把这段可复用处理逻辑集中封装。
        self._proxy_request() # 调用这行代码对应的处理能力，推进当前业务流程。

    def do_DELETE(self):  # 定义 do_DELETE 函数，把这段可复用处理逻辑集中封装。
        self._proxy_request() # 调用这行代码对应的处理能力，推进当前业务流程。

    def do_PATCH(self):  # 定义 do_PATCH 函数，把这段可复用处理逻辑集中封装。
        self._proxy_request() # 调用这行代码对应的处理能力，推进当前业务流程。

    def do_OPTIONS(self):  # 定义 do_OPTIONS 函数，把这段可复用处理逻辑集中封装。
        if self.path.startswith("/api/"):  # 判断 self.path.startswith("/api/")，决定是否进入这个处理分支。
            self._proxy_request() # 调用这行代码对应的处理能力，推进当前业务流程。
            return # 返回计算或组装后的结果，交给调用方继续使用。
        self.send_response(HTTPStatus.NO_CONTENT) # 调用这行代码对应的处理能力，推进当前业务流程。
        self.end_headers() # 调用这行代码对应的处理能力，推进当前业务流程。

    def end_headers(self):  # 定义 end_headers 函数，把这段可复用处理逻辑集中封装。
        self.send_header("Cache-Control", "no-store") # 调用这行代码对应的处理能力，推进当前业务流程。
        super().end_headers() # 调用这行代码对应的处理能力，推进当前业务流程。

    def translate_path(self, path: str) -> str:  # 定义 translate_path 函数，把这段可复用处理逻辑集中封装。
        translated = super().translate_path(path) # 设置 translated，保存后续处理需要使用的值。
        requested = Path(translated) # 设置 requested，保存后续处理需要使用的值。
        if requested.exists():  # 判断 requested.exists()，决定是否进入这个处理分支。
            return translated  # 返回当前函数的处理结果或页面要渲染的结构。
        if "." not in Path(urlsplit(path).path).name:  # 判断 "." not in Path(urlsplit(path).path).name，决定是否进入这个处理分支。
            return str(self.index_file)  # 返回当前函数的处理结果或页面要渲染的结构。
        return translated  # 返回当前函数的处理结果或页面要渲染的结构。

    def log_message(self, fmt: str, *args):  # 定义 log_message 函数，把这段可复用处理逻辑集中封装。
        message = fmt % args # 设置 message，保存后续处理需要使用的值。
        print(f"[preview] {self.address_string()} {message}") # 调用这行代码对应的处理能力，推进当前业务流程。

    def _proxy_request(self):  # 定义 _proxy_request 函数，把这段可复用处理逻辑集中封装。
        target = f"{self.api_base}{self.path}" # 设置 target，保存后续处理需要使用的值。
        body = None # 设置 body，保存后续处理需要使用的值。
        content_length = self.headers.get("Content-Length") # 设置 content_length，保存后续处理需要使用的值。
        if content_length:  # 判断 content_length，决定是否进入这个处理分支。
            body = self.rfile.read(int(content_length)) # 设置 body，保存后续处理需要使用的值。

        headers = { # 设置 headers，保存后续处理需要使用的值。
            key: value # 执行当前语句，完成该位置对应的数据处理或流程控制。
            for key, value in self.headers.items()  # 遍历数据集合，逐项执行同一套处理逻辑。
            if key.lower() not in HOP_BY_HOP_HEADERS and key.lower() != "host"  # 判断 key.lower() not in HOP_BY_HOP_HEADERS and key.lower() != "host"，决定是否进入这个处理分支。
        }
        request = Request(target, data=body, headers=headers, method=self.command) # 设置 request，保存后续处理需要使用的值。

        try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
            with urlopen(request, timeout=20) as response: # 打开上下文资源，并在代码块结束后自动清理。
                self.send_response(response.status) # 调用这行代码对应的处理能力，推进当前业务流程。
                for key, value in response.headers.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                    if key.lower() in HOP_BY_HOP_HEADERS:  # 判断 key.lower() in HOP_BY_HOP_HEADERS，决定是否进入这个处理分支。
                        continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    self.send_header(key, value) # 调用这行代码对应的处理能力，推进当前业务流程。
                self.end_headers() # 调用这行代码对应的处理能力，推进当前业务流程。
                self.wfile.write(response.read()) # 调用这行代码对应的处理能力，推进当前业务流程。
        except HTTPError as error:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            payload = error.read() # 设置 payload，保存后续处理需要使用的值。
            self.send_response(error.code) # 调用这行代码对应的处理能力，推进当前业务流程。
            for key, value in error.headers.items():  # 遍历数据集合，逐项执行同一套处理逻辑。
                if key.lower() in HOP_BY_HOP_HEADERS:  # 判断 key.lower() in HOP_BY_HOP_HEADERS，决定是否进入这个处理分支。
                    continue # 执行当前语句，完成该位置对应的数据处理或流程控制。
                self.send_header(key, value) # 调用这行代码对应的处理能力，推进当前业务流程。
            self.end_headers() # 调用这行代码对应的处理能力，推进当前业务流程。
            self.wfile.write(payload) # 调用这行代码对应的处理能力，推进当前业务流程。
        except URLError as error:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
            self.send_response(HTTPStatus.BAD_GATEWAY) # 调用这行代码对应的处理能力，推进当前业务流程。
            self.send_header("Content-Type", "application/json; charset=utf-8") # 调用这行代码对应的处理能力，推进当前业务流程。
            self.end_headers() # 调用这行代码对应的处理能力，推进当前业务流程。
            payload = json.dumps( # 设置 payload，保存后续处理需要使用的值。
                {
                    "code": 502, # 执行当前语句，完成该位置对应的数据处理或流程控制。
                    "message": f"Preview proxy failed: {error.reason}", # 执行当前语句，完成该位置对应的数据处理或流程控制。
                }
            ).encode("utf-8") # 调用这行代码对应的处理能力，推进当前业务流程。
            self.wfile.write(payload) # 调用这行代码对应的处理能力，推进当前业务流程。


def main():  # 定义 main 函数，把这段可复用处理逻辑集中封装。
    parser = argparse.ArgumentParser() # 设置 parser，保存后续处理需要使用的值。
    parser.add_argument("--host", default="127.0.0.1") # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--port", type=int, default=4173) # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--dist", default=str(Path(__file__).resolve().parents[1] / "dist")) # 调用这行代码对应的处理能力，推进当前业务流程。
    parser.add_argument("--api-base", default="http://127.0.0.1:8000") # 调用这行代码对应的处理能力，推进当前业务流程。
    args = parser.parse_args() # 设置 args，保存后续处理需要使用的值。

    dist_dir = Path(args.dist).resolve() # 设置 dist_dir，保存后续处理需要使用的值。
    index_file = dist_dir / "index.html" # 设置 index_file，保存后续处理需要使用的值。
    if not index_file.exists():  # 判断 not index_file.exists()，决定是否进入这个处理分支。
        raise SystemExit(f"dist not found: {index_file}")  # 主动抛出异常，中止当前流程并把错误交给上层处理。

    def handler(*handler_args, **handler_kwargs):  # 定义 handler 函数，把这段可复用处理逻辑集中封装。
        return PreviewHandler(  # 返回当前函数的处理结果或页面要渲染的结构。
            *handler_args,
            directory=str(dist_dir), # 设置 directory，保存后续处理需要使用的值。
            api_base=args.api_base, # 设置 api_base，保存后续处理需要使用的值。
            index_file=index_file, # 设置 index_file，保存后续处理需要使用的值。
            **handler_kwargs,
        )

    server = ThreadingHTTPServer((args.host, args.port), handler) # 设置 server，保存后续处理需要使用的值。
    print(f"Preview server running on http://{args.host}:{args.port}") # 调用这行代码对应的处理能力，推进当前业务流程。
    print(f"Serving dist: {dist_dir}") # 调用这行代码对应的处理能力，推进当前业务流程。
    print(f"Proxying /api to: {args.api_base}") # 调用这行代码对应的处理能力，推进当前业务流程。
    try:  # 开始异常保护，防止外部请求、解析或数据库操作失败直接中断流程。
        server.serve_forever() # 调用这行代码对应的处理能力，推进当前业务流程。
    except KeyboardInterrupt:  # 捕获上面 try 中出现的异常，并进行日志记录或降级处理。
        pass # 执行当前语句，完成该位置对应的数据处理或流程控制。
    finally:  # 无论成功还是失败都执行这里的收尾逻辑。
        server.server_close() # 调用这行代码对应的处理能力，推进当前业务流程。


if __name__ == "__main__":  # 判断 __name__ == "__main__"，决定是否进入这个处理分支。
    main() # 调用这行代码对应的处理能力，推进当前业务流程。
