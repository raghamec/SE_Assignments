import asyncio
import os
from dotenv import load_dotenv
from autogen_agentchat.agents import AssistantAgent
from autogen_ext.models.openai import OpenAIChatCompletionClient
from ddgs import DDGS

load_dotenv()


def web_search(query: str) -> str:
    """Search DuckDuckGo for recent weather news and return top results as text."""
    try:
        results = list(DDGS().news(query, max_results=3))
        if not results:
            results = list(DDGS().text(query, max_results=3))
    except Exception as exc:
        return f"Search failed: {exc}"

    if not results:
        return "No results found."

    lines = []
    for r in results:
        title = r.get("title", "No title")
        body = r.get("body", "")
        url = r.get("url") or r.get("href", "")
        lines.append(f"{title} - {body}\n{url}")
    return "\n\n".join(lines)


async def main():
    city = input("Enter the city name to get weather news: ").strip()
    if not city:
        print("City name cannot be empty.")
        return

    model_client = OpenAIChatCompletionClient(
        model="gpt-4o-mini",
        api_key=os.getenv("OPENAI_API_KEY"),
    )

    agent = AssistantAgent(
        name="Weather_Agent",
        system_message=(
            "You are a weather news assistant. Always call the web_search tool "
            "first to get current weather news for the requested city. Keep "
            "answers short and concise."
        ),
        model_client=model_client,
        tools=[web_search],
        reflect_on_tool_use=True,
    )

    try:
        result = await agent.run(
            task=(
                f"Search the web for weather news for {city} and return the "
                "results in exact 3 bullet points with max of 10 words each."
            )
        )
        print("Weather News Results:")
        print(result.messages[-1].content)
    finally:
        await model_client.close()


if __name__ == "__main__":
    asyncio.run(main())