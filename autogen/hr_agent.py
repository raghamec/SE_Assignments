from dotenv import load_dotenv
import os
import asyncio
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_agentchat.ui import Console


load_dotenv()


role = input("Give a role to get brief job description:")

model_client = OpenAIChatCompletionClient(model="gpt-4o-mini",api_key=os.getenv("OPENAI_API_KEY"))

HRAgent = AssistantAgent(name="Human_Resource_Agent",model_client=model_client, system_message="You're an HR Assistant with 10+ years of experience")

# await Console(agent.run_stream(task="5 line job description for Junion Python Developer "))

async def main():
    await Console(HRAgent.run_stream(task=f"List 5 line job description for {role} with each line not more than 10 words"))
    await model_client.close()

asyncio.run(main())