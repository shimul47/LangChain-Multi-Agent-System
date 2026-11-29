# from src.tools.tools import web_search,scrape_url

# # output = web_search("tell me about sohanur rahman shimul a student of brac university")
# # print(output)

# # output = scrape_url("https://www.worldatlas.com/articles/what-is-the-capital-of-bangladesh.html")
# # print(output)

# res = scrape_url.invoke("https://www.worldatlas.com/articles/what-is-the-capital-of-bangladesh.html")
# print(res)

from src.pipelines.pipeline import run_research_pipeline

topic = "The implact of AI on the job market in 2026"
run_research_pipeline(topic)