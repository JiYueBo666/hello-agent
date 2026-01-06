from openai import api_key
from serpapi import SerpApiClient
import os
from dotenv import load_dotenv
import re, math

load_dotenv()


def search(query: str) -> str:
    print(f"正在执行 [SerpApi] 网页搜索 :{query}")
    try:
        api_key = os.getenv("SERPAPI_API_KEY")
        if not api_key:
            return "search api 未在 .env文件"
        params = {
            "engine": "google",
            "q": query,
            "api_key": api_key,
            "gl": "cn",
            "hl": "zh-cn",
        }

        client = SerpApiClient(params)
        results = client.get_dict()

        if "answer_box_list" in results:
            return "\n".join(results["answer_box_list"])
        if "answer_box" in results and "answer" in results["answer_box"]:
            return results["answer_box"]["answer"]
        if "knowledge_graph" in results and "description" in results["knowledge_graph"]:
            return results["knowledge_graph"]["description"]
        if "organic_results" in results and results["organic_results"]:
            # 如果没有直接答案，则返回前三个有机结果的摘要
            snippets = [
                f"[{i+1}] {res.get('title', '')}\n{res.get('snippet', '')}"
                for i, res in enumerate(results["organic_results"][:3])
            ]
            return "\n\n".join(snippets)
    except Exception as e:
        return f"搜索时发生错误:{e}"


def calculate(expression: str) -> str:
    print(f"正在执行 [Calculator] 计算 :{expression}")
    try:
        result = eval(expression)
        return str(result)
    except Exception as e:
        return f"计算时发生错误:{e}"


def func1(param):
    return f""


def get_weather(location: str):
    """获取某地天气"""
    return f"查询 {location} 的天气：晴，25°C"


def create_event(title: str, date: str, time: str):
    """创建日历事件"""
    return f"已创建事件: '{title}'，时间: {date} {time}"


def translate(text: str, target_lang: str):
    """翻译文本到目标语言"""
    return f"将 '{text}' 翻译为 {target_lang}: 'Bonjour!'（模拟）"


from typing import Any, Dict, final


class ToolExecutor:
    """ """

    def __init__(self) -> None:
        self.tools: Dict[str, Dict[str, Any]] = {}

    def registerTool(self, name: str, description: str, func: callable):
        if name in self.tools:
            print(f"工具{name}已经存在")
        self.tools[name] = {"description": description, "func": func}
        print(f"工具 {name} 已注册")

    def getTool(self, name: str) -> callable:
        return self.tools.get(name, {}).get("func")

    def getAvailableTools(self):
        return "\n".join(
            [f"- {name}: {info['description']}" for name, info in self.tools.items()]
        )  # 各项采用\n相连


if __name__ == "__main__":

    tool_executor = ToolExecutor()
    search_desc = "一个网页搜索引擎。当你需要回答关于时事、事实以及在你的知识库中找不到的信息时，应使用此工具。"
    tool_executor.registerTool("Search", search_desc, search)
    calculate_desc = "一个计算工具。当你需要进行数学计算时，应使用此工具。输入为字符串类型的数学表达式,包含阿拉伯数字和运算符。"
    tool_executor.registerTool("Calculate", calculate_desc, calculate)
    result = tool_executor.getAvailableTools()
    print(type(result))
    print(result)
