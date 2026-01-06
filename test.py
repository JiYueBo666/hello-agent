s = """
result:
    - item1
    - item2
    - item3
"""
import re

match = re.search(r"result:\s*(.*?)(?=\n\S|$)", s, re.DOTALL)
if match:
    content = match.group(1).strip()
    print(content)
