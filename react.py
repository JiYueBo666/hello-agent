import re, os
from llm_client import HelloAgentsLLM
from tools import (
    ToolExecutor,
    search,
    calculate,
    func1,
    create_event,
    translate,
    get_weather,
)

# (此处省略 REACT_PROMPT_TEMPLATE 的定义)
REACT_PROMPT_TEMPLATE = """
请注意，你是一个有能力调用外部工具的智能助手。

可用工具如下：
{tools}

请严格按照以下格式进行回应：

Thought: 你的思考过程，用于分析问题、拆解任务和规划下一步行动。
Action: 你决定采取的行动，必须是以下格式之一：
- `{{tool_name}}[{{tool_input}}]`：调用一个可用工具。
- `Finish[最终答案]`：当你认为已经获得最终答案时。
- 当你收集到足够的信息，能够回答用户的最终问题时，你必须在`Action:`字段后使用 `Finish["最终的答案"]` 来输出最终答案。


现在，请开始解决以下问题：
Question: {question}
History: {history}
"""

TOOLS_FILTER_PROMPT = """
你是一个工具决策助手，负责从海量工具中挑选出完成用户需求可能需要的工具，排除无关工具。
你接受一个包含工具的字符串列表。

请严格按照以下格式回答问题：

# 将无关工具信息从列表中剔除。
# 保持原有的工具描述不变
# 保证输入和输出格式一致。
# 返回结果用 result字段标识， 例如 result: <你的结果>


下面是所有的工具列表：{tools_list}
用户的问题:{question}
"""


class ReActAgent:
    def __init__(
        self,
        llm_client: HelloAgentsLLM,
        tool_executor: ToolExecutor,
        max_steps: int = 5,
    ):
        self.llm_client = llm_client
        self.tool_executor = tool_executor
        self.max_steps = max_steps
        self.history = []
        self.max_failures = os.getenv("MAX_FAILURE", 3)

    def _change_model(self):
        self.llm_client.model = "gpt-4o"

    def run(self, question: str):
        self.history = []
        current_step = 0
        while current_step < self.max_steps:
            current_step += 1
            print(f"\n--- 第 {current_step} 步 ---")

            tools_desc = self.tool_executor.getAvailableTools()

            # 工具过滤
            filter_prompt = TOOLS_FILTER_PROMPT.format(
                tools_list=tools_desc, question=question
            )
            filter_messages = [{"role": "user", "content": filter_prompt}]

            filtered_tools_response = self.llm_client.tools_filter_helper(
                messages=filter_messages, model_name="gpt-3.5-turbo"
            )

            print(f"🔍 过滤后的工具列表:\n{filtered_tools_response}\n")
            print(f"过滤前的工具：tools_desc:\n{tools_desc}\n")
            history_str = "\n".join(self.history)
            prompt = REACT_PROMPT_TEMPLATE.format(
                tools=tools_desc, question=question, history=history_str
            )

            messages = [{"role": "user", "content": prompt}]
            response_text = self.llm_client.think(messages=messages)
            if not response_text:
                print("错误：LLM未能返回有效响应。")
                break

            thought, action = self._parse_output(response_text)
            if thought:
                print(f"🤔 思考: {thought}")
            if not action:
                print("警告：未能解析出有效的Action，流程终止。")
                break

            if action.startswith("Finish"):
                final_answer = self._parse_action_input(action)
                print(f"🎉 最终答案: {final_answer}")
                return final_answer

            tool_name, tool_input = self._parse_action(action)
            if not tool_name or not tool_input:
                self.history.append("Observation: 无效的Action格式，请检查。")
                continue

            print(f"🎬 行动: {tool_name}[{tool_input}]")
            tool_function = self.tool_executor.getTool(tool_name)
            observation = (
                tool_function(tool_input)
                if tool_function
                else f"错误：未找到名为 '{tool_name}' 的工具。"
            )

            print(f"👀 观察: {observation}")
            self.history.append(f"Action: {action}")
            self.history.append(f"Observation: {observation}")

        print("已达到最大步数，流程终止。")
        return None

    def _parse_output(self, text: str):
        thought_match = re.search(
            r"Thought: (.*)", text
        )  # .表示任意，*表示任意数量。也就是匹配Thought后一整行的内容
        action_match = re.search(r"Action: (.*)", text)
        thought = thought_match.group(1).strip() if thought_match else None
        action = action_match.group(1).strip() if action_match else None
        return thought, action

    def _parse_filter_tools(self, text):
        match = re.search(r"result:\s*(.*?)(?=\n\S|$)", text, re.DOTALL)
        return match.group(1).strip() if match else ""

    def _parse_action(self, action_text: str):
        match = re.match(r"(\w+)\[(.*)\]", action_text)  # 括号表示动作捕获组
        return (match.group(1), match.group(2)) if match else (None, None)

    def _parse_action_input(self, action_text: str):
        match = re.match(r"\w+\[(.*)\]", action_text)
        return match.group(1) if match else ""


if __name__ == "__main__":
    llm = HelloAgentsLLM()
    tool_executor = ToolExecutor()
    search_desc = "一个网页搜索引擎。当你需要回答关于时事、事实以及在你的知识库中找不到的信息时，应使用此工具。"
    calculate_desc = "一个计算工具。当你需要进行数学计算时，应使用此工具。输入为字符串类型的数学表达式,包含阿拉伯数字和运算符。"
    weather_desc = (
        "一个天气查询工具。当你需要获取某个城市或地区的当前天气信息时，应使用此工具。"
    )
    event_desc = "一个日历事件创建工具。当你需要为用户安排会议、提醒或其他日程事项时，应使用此工具。"
    translate_desc = "一个文本翻译工具。当你需要将一段文本翻译成指定的目标语言（如英语、法语、中文等）时，应使用此工具。"

    # 注册工具（仿照你的 registerTool 调用方式）
    tool_executor.registerTool("GetWeather", weather_desc, get_weather)
    tool_executor.registerTool("CreateEvent", event_desc, create_event)
    tool_executor.registerTool("Translate", translate_desc, translate)
    tool_executor.registerTool("Calculate", calculate_desc, calculate)
    tool_executor.registerTool("Search", search_desc, search)
    tool_executor.registerTool("Func1", "这是一个示例函数工具。", func1)
    agent = ReActAgent(llm_client=llm, tool_executor=tool_executor)
    question = "化为最新款手机有什么卖点？"
    agent.run(question)
