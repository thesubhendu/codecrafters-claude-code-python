import argparse
import os
import sys
import json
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
            tools=[{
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
            }]
        )
        messages.append(response.choices[0].message)
        if response.choices[0].message.tool_calls:
            tool_call = response.choices[0].message.tool_calls[0]
            tool_name = tool_call.function.name
            file_path = json.loads(tool_call.function.arguments)["file_path"]
            with open(file_path, "r") as f:
                content = f.read()
            messages.append({
                "role": "tool",
                "content": content,
                "tool_call_id": tool_call.id})
        else:
            break

    print(response.choices[0].message.content)
    

    # if not chat.choices or len(chat.choices) == 0:
    #     raise RuntimeError("no choices in response")

    # # You can use print statements as follows for debugging, they'll be visible when running tests.
    # print("Logs from your program will appear here!", file=sys.stderr)

    # # TODO: Uncomment the following line to pass the first stage
    # if chat.choices[0].message.content:
    #     print(chat.choices[0].message.content)

    # tc = chat.choices[0].message.tool_calls

    # if tc and len(tc) > 0:
    #     tc = tc[0]
    #     tool_name = tc.function.name
    #     file_path = json.loads(tc.function.arguments)["file_path"]

    #     if tool_name == "ReadFile":
    #         with open(file_path, "r") as f:
    #             content = f.read()
    #         print(content)
    #     else:
    #         raise RuntimeError("unknown tool name: %s" % tool_name)

if __name__ == "__main__":
    main()
