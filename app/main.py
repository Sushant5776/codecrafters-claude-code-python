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

	# You can use print statements as follows for debugging, they'll be visible when running tests.
	print("Logs from your program will appear here!", file=sys.stderr)
			
	while True:
		chat = client.chat.completions.create(
			model="anthropic/claude-haiku-4.5",
			messages=messages,
			tools=[
				{
					"type": "function",
					"function": {
						"name": "Read",
						"description": "Read and return the contents of a file",
						"parameters": {
							"type": "object",
							"properties": {
								"file_path": {
									"type": "string",
									"description": "The path to the file to read",
								}
							},
							"required": ["file_path"],
						},
					},
				},
				{
					"type": "function",
					"function": {
						"name": "Write",
						"description": "Write content to a file",
						"parameters": {
						"type": "object",
						"required": ["file_path", "content"],
						"properties": {
							"file_path": {
							"type": "string",
							"description": "The path of the file to write to"
							},
							"content": {
							"type": "string",
							"description": "The content to write to the file"
							}
						}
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
			],
		)
		
		if not chat.choices or len(chat.choices) == 0:
			raise RuntimeError("no choices in response")
	
		choice = chat.choices[0]
		message = choice.message

		messages.append(message)

		if not message.tool_calls:
			print(chat.choices[0].message.content)
			exit(0)
	
		for tool_call in message.tool_calls:
			function_name = tool_call.function.name
			function_arguments = json.loads(tool_call.function.arguments)

			match function_name:
				case "Read":
					file_path = function_arguments["file_path"]

					if not os.path.exists(file_path):
						raise FileNotFoundError(f"File not found: {file_path}")

					with open(file_path, "r") as file:
						file_content = file.read()

					messages.append({
						"role": "tool",
						"tool_call_id": tool_call.id,
						"content": file_content,
					})
				case "Write":
					file_path = function_arguments["file_path"]
					content = function_arguments["content"]

					with open(file_path, "w") as file:
						file.write(content)
					
					messages.append({
						"role": "tool",
						"tool_call_id": tool_call.id,
						"content": content
					})
				case "Bash":
					command = function_arguments["command"]
					result = subprocess.run(command, shell=True, capture_output=True, text=True)
					messages.append({
						"role": "tool",
						"tool_call_id": tool_call.id,
						"content": result.stdout if result.returncode == 0 else result.stderr
					})
				case _:
					raise ValueError(f"Unknown function: {function_name}")


if __name__ == "__main__":
	main()
