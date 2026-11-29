# 🔬 LangChain Multi-Agent Research Assistant

Enter a topic and get a research report with a critic's review. Two LangChain agents search and read the web, then two LLM chains write and evaluate the report.

**Built with:** LangChain · Google Gemini · Tavily Search · Streamlit

![Research Assistant web interface with a topic input, example topics and the four pipeline steps](assets/screenshot.png)

## Features

- Web search through Tavily
- Page scraping with fallback extraction methods
- A structured report: introduction, key findings, conclusion and sources
- An automatic critique with a score out of 10
- A web interface with step-by-step progress and Markdown report download
- A command-line pipeline

## How it works

```mermaid
flowchart LR
    T([Topic]) --> S[1. Search Agent]
    S --> R[2. Reader Agent]
    R --> W[3. Writer Chain]
    S --> W
    W --> C[4. Critic Chain]
    W --> O([Report])
    C --> F([Review])
    S <-.-> WS[[web_search]]
    R <-.-> SU[[scrape_url]]
```

| Step | Component | Input | What it does | Output |
|---|---|---|---|---|
| 1 | Search Agent | Topic | Uses `web_search` to find information | Search findings |
| 2 | Reader Agent | Search findings | Picks a relevant URL and reads it with `scrape_url` | Detailed content |
| 3 | Writer Chain | Topic, findings and content | Drafts the report | Markdown report |
| 4 | Critic Chain | Report | Lists strengths and areas to improve | Score and verdict |

**Agents and chains:** an agent (`create_agent`) is given a tool and decides how to call it. A chain (`prompt | llm | StrOutputParser()`) is a fixed sequence: it fills a prompt, calls the model and returns text.

The steps run one after another, and each passes its output forward in a Python dictionary. The critic's feedback is shown to you; it is not sent back to the writer for revision.

### Tools

**`web_search(query)`** requests up to 2 results from Tavily. For each, it returns the title, URL and the first 300 characters of the content.

**`scrape_url(url)`** downloads a page (15-second timeout) and returns up to 5,000 characters of text. It tries these methods in order:

1. `trafilatura`
2. `readability-lxml` with BeautifulSoup
3. BeautifulSoup on the full page

If the request fails, the tool returns an error message as text.

## Project structure

```
LangChain-Multi-Agent-System/
├── app.py                  # Streamlit web interface
├── main.py                 # Command-line entry point
├── requirments.txt         # Python dependencies
├── assets/
│   └── screenshot.png      # Screenshot used in this README
├── .env                    # API keys (you create this; ignored by git)
├── LICENSE
├── README.md
└── src/
    ├── agents/
    │   └── agents.py       # Gemini model, two agents, writer and critic chains
    ├── pipelines/
    │   └── pipeline.py     # Four-step pipeline used by main.py
    └── tools/
        └── tools.py        # web_search and scrape_url
```

## Getting started

### Requirements

- Python 3.10 or newer
- A [Google AI Studio](https://aistudio.google.com/apikey) API key
- A [Tavily](https://app.tavily.com) API key

### 1. Clone the repository

```bash
git clone https://github.com/shimul47/LangChain-Multi-Agent-System.git
cd LangChain-Multi-Agent-System
```

### 2. Create a virtual environment

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirments.txt
```

> The filename is spelled `requirments.txt` in this repository.

### 4. Add your API keys

Create a `.env` file in the project root:

```env
GOOGLE_API_KEY=your_google_api_key
TAVILY_API_KEY=your_tavily_api_key
```

Keep real keys out of your code and commits.

## Usage

Run all commands from the project root. Each research run uses your Gemini and Tavily quota.

### Web interface

```bash
streamlit run app.py
```

Open the local address shown in the terminal (usually `http://localhost:8501`).

1. Enter a topic or pick an example.
2. Click **Start research** and follow the four steps.
3. Read the **Report**, **Review** and **Research notes** tabs.
4. Download the report as a `.md` file if you want to keep it.

If a step fails, the app shows the error and keeps the results of completed steps.

### Command line

Set `topic` in `main.py`, then run:

```bash
python main.py
```

### From your own code

```python
from src.pipelines.pipeline import run_research_pipeline

state = run_research_pipeline("The impact of AI on the job market")
print(state["report"])
print(state["feedback"])
```

The returned dictionary has four keys: `search_results`, `scraped_content`, `report` and `feedback`.

## Configuration

| Setting | File | Current value |
|---|---|---|
| Gemini model | `.env` (`GEMINI_MODEL`) | `gemini-3.5-flash` by default |
| Gemini requests per minute | `.env` (`GEMINI_RPM`) | 4 by default |
| Request timeout and retry setting | `src/agents/agents.py` | 120 seconds, `max_retries=2` |
| Number of search results | `src/tools/tools.py` | 2 |
| Scraped text limit | `src/tools/tools.py` | 5,000 characters |
| Search text passed to the reader (web) | `app.py` | 4,000 characters |
| Search text passed to the reader (command line) | `src/pipelines/pipeline.py` | 800 characters |
| Writer and critic prompts | `src/agents/agents.py` | See file |

The web interface and `pipeline.py` implement the four steps separately, so a change to the workflow may need to be made in both.

## Troubleshooting

| Problem | What to try |
|---|---|
| `ModuleNotFoundError` for a package | Activate your environment and reinstall the dependencies. Check that the same Python installs and runs the project. |
| `ModuleNotFoundError: No module named 'src...'` | Run from the project root and check the filename in the import. |
| Invalid or missing API key | Check `.env`. A key already set in your system takes priority over the one in `.env`. |
| Model returns `404 NOT_FOUND` | The model may not be available to your account. Set `GEMINI_MODEL` in `.env`. |
| `429 RESOURCE_EXHAUSTED` | Read the error to see which limit you hit. For a per-minute limit, wait or lower `GEMINI_RPM`. For a daily limit, wait for it to reset, change the model or upgrade your plan. |
| A run is slow | Requests are spaced out to respect rate limits. At the default of 4 per minute, expect to wait between steps. If your plan allows more, raise `GEMINI_RPM`. |
| `Function must have a docstring` | Every `@tool` function needs a docstring or a `description` argument. |

## Limitations

- The reader is asked to scrape only one URL, and search returns few results, so research depth is limited.
- Some websites block scraping or load content with JavaScript, which these tools don't run.
- Reports and scores are generated by an LLM and can be wrong. Check important facts against the sources.
- Command-line search and reader output may appear as raw content blocks, because `pipeline.py` reads `.content` rather than `.text`.

## License

Released under the [MIT License](LICENSE).

## Author

Developed by **Shimul** ([@shimul47](https://github.com/shimul47))
