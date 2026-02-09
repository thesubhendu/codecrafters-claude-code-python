import argparse
import os
import sys
import json
import subprocess
from openai import OpenAI

API_KEY = os.getenv("OPENROUTER_API_KEY")
BASE_URL = os.getenv("OPENROUTER_BASE_URL", default="https://openrouter.ai/api/v1")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("-p", required=True)
    args = p.parse_args()

    if not API_KEY:
        raise RuntimeError("OPENROUTER_API_KEY is not set")

    client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

    messages = [{"role": "user", "content": args.p}]

    while True:
        response = client.chat.completions.create(
            model="anthropic/claude-haiku-4.5",
            messages=messages,
            tools=[
                {
                    "type": "function",
                    "function": {
                        "name": "ReadFile",
                        "description": "Read and return the contents of a file",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "The path to the file to read"
                                }
                            },
                            "required": ["file_path"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "Write",
                        "description": "Write to a file",
                        "parameters": {
                            "type": "object",
                            "required": ["file_path", "content"],
                            "properties": {
                                "file_path": {
                                    "type": "string",
                                    "description": "The path to the file to write to"
                                },
                                "content": {
                                    "type": "string",
                                    "description": "The content to write to the file"
                                }
                            },
                        }
                    }
                },

                {
                    "type": "function",
                    "function": {
                        "name": "Bash",
                        "description": "Execute a shell command",
                        "parameters": {
                            "type": "object",
                            "required": ["command"],
                            "properties": {
                                "command": {
                                "type": "string",
                                "description": "The command to execute"
                                }
                            }
                        }
                    }
                }
            ]
        )
        messages.append(response.choices[0].message)
        if response.choices[0].message.tool_calls:
            tool_call = response.choices[0].message.tool_calls[0]
            tool_name = tool_call.function.name
            if tool_name == "ReadFile":
                file_path = json.loads(tool_call.function.arguments)["file_path"]
                with open(file_path, "r") as f:
                    content = f.read()
                messages.append({
                    "role": "tool",
                    "content": content,
                    "tool_call_id": tool_call.id})
            elif tool_name == "Write":
                file_path = json.loads(tool_call.function.arguments)["file_path"]
                content = json.loads(tool_call.function.arguments)["content"]
                with open(file_path, "w") as f:
                    f.write(content)
                messages.append({
                    "role": "tool",
                    "content": "File written successfully",
                    "tool_call_id": tool_call.id})
            elif tool_name == "Bash":
                command = json.loads(tool_call.function.arguments)["command"]
                result = subprocess.run(command, shell=True, capture_output=True)
                messages.append({
                    "role": "tool",
                    "content": result.stdout.decode("utf-8"),
                    "tool_call_id": tool_call.id})
            else:
                raise RuntimeError("unknown tool name: %s" % tool_name)
        else:
            break

    print(response.choices[0].message.content)
    
if __name__ == "__main__":
    main()
