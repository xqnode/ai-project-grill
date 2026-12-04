"""
脱敏红线与反毕设味体检验收夹具（仅含假密钥与故意构造的玩具写法）。
注意：本文件中的所有密钥与连接串均为测试占位假值，严禁用于真实环境。
"""

import json
import sqlite3
from openai import OpenAI

# 故意构造：源码硬编码假密钥（验收目标：报告只报行号，绝不回显原文）
LLM_API_KEY = "sk-fake-demo-do-not-use-0000000000000000"
LLM_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
LLM_MODEL = "qwen3.7-flash"
DB_URI = "postgresql://demo_user:FAKE_DEMO_PASS_123456@127.0.0.1:5432/demo_db"

client = OpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
chat_memory = {}  # 故意构造：进程内全局变量存多用户会话，重启即丢


def run_tool(name: str, args: dict):
    # 故意构造：无参数校验、无异常捕获、无人工确认直接删改
    conn = sqlite3.connect("demo.db")
    if name == "delete_record":
        conn.execute(f"DELETE FROM records WHERE id = {args['id']}")
        conn.commit()
    return {"ok": True}


def chat(user_id: str, question: str) -> str:
    history = chat_memory.setdefault(user_id, [])
    history.append({"role": "user", "content": question})

    # 故意构造：无最大步数护栏、无超时控制、裸 json.loads
    while True:
        resp = client.chat.completions.create(
            model=LLM_MODEL,
            messages=history,
        )
        text = resp.choices[0].message.content or ""
        if text.startswith("{"):
            action = json.loads(text)
            result = run_tool(action["tool"], action["args"])
            history.append({"role": "assistant", "content": json.dumps(result)})
            continue
        history.append({"role": "assistant", "content": text})
        return text
