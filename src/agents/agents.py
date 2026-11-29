import os

from langchain.agents import create_agent
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.rate_limiters import InMemoryRateLimiter
from src.tools.tools import web_search, scrape_url
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()  

# The free tier allows only a few requests per minute, so space them out.
rate_limiter = InMemoryRateLimiter(
    requests_per_second=float(os.getenv("GEMINI_RPM", "4")) / 60,
    max_bucket_size=1,
)

llm = ChatGoogleGenerativeAI(
    rate_limiter=rate_limiter,
    model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash"),  # override in .env
    timeout=120,    # seconds per request, so a stalled call can't hang the app
    max_retries=2,  # fail with an error instead of retrying for a long time
)
# response = llm.invoke("Hello, Gemini!")
# print(response.content)

#1st agent
def build_search_agent():
    return create_agent(
        model=llm,
        tools=[web_search],
        system_prompt="Call web_search once, then answer from its results. "
                      "Search a second time only if the first results are unusable.",
    )

#reader Agent
def build_reader_agent():
    return create_agent(
        model=llm,
        tools=[scrape_url],
        system_prompt="Call scrape_url on the single most relevant URL, then summarize the page. "
                      "Try one other URL only if the first one fails.",
    )


#writer chain
writer_prompt = ChatPromptTemplate.from_messages([
    ("system", "You are an expert research writer. Write clear, structured and insightful reports."),
    ("human", """Write a detailed research report on the topic below.
        Topic: {topic}
        Research Gathered: {research}
            Structure the report as:
            - Introduction
            - Key Findings (minimum 3 well-explained points)
            - Conclusion
            - Sources (list all URLs found in the research)
            Be detailed, factual and professional."""),
    ])

writer_chain = writer_prompt | llm | StrOutputParser()

#critic_chain 

critic_prompt = ChatPromptTemplate.from_messages([
     ("system", "You are a sharp and constructive research critic. Be honest and specific."),
    ("human", """Review the research report below and evaluate it strictly.
        Report: {report}
        Respond in this exact format:
        Score: X/10
        Strengths:
        - ...
        - ...

        Areas to Improve:
        - ...
        - ...

        One line verdict:
        ..."""),
    ])

critic_chain = critic_prompt | llm | StrOutputParser()