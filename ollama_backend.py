"""可选的本地语言模型接口，仅在传入 --model 时使用。"""
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from study_tools import tool_schemas


def make_decider(model):
    def decide(messages):
        payload = {
            "model": model, "messages": messages,
            "tools": tool_schemas(), "stream": False,
        }
        request = Request(
            "http://127.0.0.1:11434/api/chat",
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urlopen(request, timeout=120) as response:
                return json.load(response)["message"]
        except HTTPError as error:
            details = error.read().decode(errors="replace")[:500]
            raise RuntimeError(f"Ollama 返回 HTTP {error.code}，请检查模型名称和工具支持。{details}") from error
        except (URLError, TimeoutError) as error:
            raise RuntimeError("本机 Ollama 没有及时响应，请检查服务是否已启动。") from error

    return decide
