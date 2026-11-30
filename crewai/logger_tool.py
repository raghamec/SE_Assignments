from datetime import datetime
from pathlib import Path
from crewai.tools import tool

LOG_FILE = Path("./data/support_interactions.txt")


@tool("Append Support Log to Text File")
def append_support_log(customer_query: str, final_response: str) -> str:
    """Append the current date-time, customer query, and final response to support_interactions.txt."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = (
        f"========================================\n"
        f"Date-Time : {timestamp}\n"
        f"Query     : {customer_query.strip()}\n"
        f"Response  : {final_response.strip()}\n"
        f"========================================\n\n"
    )
    with LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(entry)
    return f"Logged interaction at {timestamp} to {LOG_FILE.resolve()}"