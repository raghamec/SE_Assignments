import os
import dotenv
from crewai.tools import tool
from crewai import Agent, Task, Crew, LLM
dotenv.load_dotenv()

# create 
llm = LLM(model="gpt-4o-mini")

# Create Email Agent 
EmailAgent = Agent(role = "Email Writer", goal="Write a clean email professionally which goes to client", backstory="You write amazing emails for clients",llm=llm)

#Create Task
EmailTask = Task(name = "Thank You Email to a client", description="Write an email to our happy client who has been supporting & engaging with us (Social Eagle) for a decade ",expected_output="write 5-6 lines of email with proper greetings and regards",agent=EmailAgent,human_input=True)

#Create Crew
crew=Crew(agents = [EmailAgent], tasks = [EmailTask])

result = crew.kickoff()

print(result)