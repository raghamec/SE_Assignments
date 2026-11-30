from crewai import Agent, Crew, Process, Task
from crewai_tools import SerperDevTool
from dotenv import load_dotenv

from logger_tool import append_support_log
from rag_system import rag_search_tool

load_dotenv()

web_search_tool = SerperDevTool()

# 1. RAG Agent
rag_agent = Agent(
    role="Internal Knowledge RAG Specialist",
    goal="Retrieve accurate, grounded answers from internal support policies and documentation for the customer query.",
    backstory=(
        "You are a meticulous knowledge-base specialist who always checks internal "
        "company documentation first and cites only what is supported by retrieved context."
    ),
    tools=[rag_search_tool],
    verbose=True,
)

# 2. Web Search Agent
web_search_agent = Agent(
    role="Web Support Researcher",
    goal="Search the web to find helpful, accurate external information or broader context for the customer query.",
    backstory=(
        "You are an investigative support researcher skilled at finding clear, reliable "
        "information from the open web when internal docs alone may not cover everything."
    ),
    tools=[web_search_tool],
    verbose=True,
)

# 3. Quality Agent
quality_agent = Agent(
    role="Customer Support Quality Assurance Lead",
    goal="Evaluate both the RAG answer and Web Search answer, select or synthesize the single best customer response, and ensure clarity and accuracy.",
    backstory=(
        "You are a senior support QA lead. You compare internal RAG findings against web search "
        "results, catch hallucinations or outdated claims, favor authoritative internal policy "
        "for company-specific rules, and craft a polite, concise, accurate final reply."
    ),
    verbose=True,
)

# 4. Document Agent
document_agent = Agent(
    role="Support Interaction Archivist",
    goal="Record the current date-time, the customer's query, and the approved final response into a plain text file.",
    backstory=(
        "You are a disciplined recordkeeping agent responsible for logging every resolved "
        "customer support interaction cleanly into the text log file."
    ),
    tools=[append_support_log],
    verbose=True,
)


def run_customer_support(customer_query: str) -> str:
    rag_task = Task(
        description=(
            f"Customer Query: '{customer_query}'\n"
            "Use the RAG Knowledge Base Search tool to find relevant internal policies, "
            "procedures, or FAQs and draft an answer based strictly on internal docs."
        ),
        expected_output="A clear RAG-based draft response and note on whether internal docs covered the query.",
        agent=rag_agent,
    )

    web_task = Task(
        description=(
            f"Customer Query: '{customer_query}'\n"
            "Use the web search tool to look up helpful information or external answers "
            "relevant to the customer's query."
        ),
        expected_output="A clear web-research-based draft response with key facts found online.",
        agent=web_search_agent,
    )

    qa_task = Task(
        description=(
            f"Customer Query: '{customer_query}'\n"
            "Review the RAG Agent's response and the Web Search Agent's response. "
            "Determine which source is more accurate and suitable for this customer query "
            "(or combine accurate non-conflicting details), resolve any contradictions, "
            "and write the final customer-facing answer."
        ),
        expected_output="The single best, accurate, customer-ready final response.",
        agent=quality_agent,
        context=[rag_task, web_task],
    )

    doc_task = Task(
        description=(
            f"Customer Query: '{customer_query}'\n"
            "Take the final approved response from the Quality Agent and call the "
            "'Append Support Log to Text File' tool with `customer_query` set to the exact "
            "customer query and `final_response` set to the Quality Agent's final answer. "
            "Then return the Quality Agent's final answer cleanly."
        ),
        expected_output="Confirmation that the log was written, followed by the final customer response.",
        agent=document_agent,
        context=[qa_task],
    )

    crew = Crew(
        agents=[rag_agent, web_search_agent, quality_agent, document_agent],
        tasks=[rag_task, web_task, qa_task, doc_task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff(inputs={"customer_query": customer_query})
    return str(result)


if __name__ == "__main__":
    # sample_query = "Can I get a refund on a digital subscription 10 days after billing?"
    sample_query = input("Enter a customer support query: ")
    final_output = run_customer_support(sample_query)
    print("\n=== FINAL RESPONSE TO CUSTOMER ===\n")
    print(final_output)