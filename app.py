import re

import streamlit as st

from src.agents.agents import build_search_agent, build_reader_agent, writer_chain, critic_chain

st.set_page_config(page_title="Research Assistant", page_icon="🔬", layout="centered")

# (key, title, description)
STEPS = [
    ("search", "Search", "Finds recent web sources"),
    ("reader", "Read", "Scrapes the best source"),
    ("writer", "Write", "Drafts the report"),
    ("critic", "Review", "Scores the draft"),
]

EXAMPLES = [
    "Future of LLMs in the tech industry",
    "Latest AI agents in 2026",
    "Roadmap for AGI in the next 5 years",
]

# Only static text goes into this HTML. Model and web output is never rendered as HTML.
CSS = """
<style>
.block-container { max-width: 860px; padding-top: 3.5rem; }
.tracker { display: grid; grid-template-columns: repeat(4, 1fr); gap: .6rem; margin: .5rem 0 1rem; }
.step { border: 1px solid rgba(128,128,128,.28); border-top-width: 3px; border-radius: 10px; padding: .7rem .8rem; }
.step b { display: block; font-size: .95rem; }
.step small { display: block; opacity: .7; line-height: 1.35; }
.step em { display: block; margin-top: .45rem; font-size: .72rem; font-style: normal; font-weight: 600; }
.step.waiting em { opacity: .5; }
.step.running { border-color: #3b82f6; background: rgba(59,130,246,.09); }
.step.done { border-top-color: #22c55e; }
.step.done em { color: #22c55e; }
.step.failed { border-color: #ef4444; background: rgba(239,68,68,.08); }
.step.failed em { color: #ef4444; }
.footer { margin-top: 3rem; padding-top: 1rem; border-top: 1px solid rgba(128,128,128,.28);
          text-align: center; font-size: .85rem; opacity: .7; }
@media (max-width: 640px) { .tracker { grid-template-columns: repeat(2, 1fr); } }
</style>
"""

LABELS = {"waiting": "Waiting", "running": "Running…", "done": "✓ Done", "failed": "✕ Failed"}


def draw_tracker(slot, results, running=None, failed=None):
    cards = []
    for key, title, desc in STEPS:
        if key == failed:
            state = "failed"
        elif key == running:
            state = "running"
        elif key in results:
            state = "done"
        else:
            state = "waiting"
        cards.append(
            f'<div class="step {state}"><b>{title}</b><small>{desc}</small>'
            f"<em>{LABELS[state]}</em></div>"
        )
    slot.markdown(f'<div class="tracker">{"".join(cards)}</div>', unsafe_allow_html=True)


def search_step(topic, results):
    response = build_search_agent().invoke({
        "messages": [("user", f"Find recent, reliable and detailed information about: {topic}. "
                              "Include the source URL for each finding.")]
    })
    # .text returns only the reply; .content can be a list of blocks with Gemini
    return response["messages"][-1].text


def reader_step(topic, results):
    response = build_reader_agent().invoke({
        "messages": [("user",
                      f"Based on the following search results about '{topic}', "
                      f"pick the most relevant URL and scrape it for deeper content.\n\n"
                      f"Search Results:\n{results['search'][:4000]}")]
    })
    return response["messages"][-1].text


def writer_step(topic, results):
    research = (f"SEARCH RESULTS:\n{results['search']}\n\n"
                f"DETAILED SCRAPED CONTENT:\n{results['reader']}")
    return writer_chain.invoke({"topic": topic, "research": research})


def critic_step(topic, results):
    return critic_chain.invoke({"report": results["writer"]})


RUNNERS = {"search": search_step, "reader": reader_step, "writer": writer_step, "critic": critic_step}


def run_pipeline(topic, slot):
    run = {"topic": topic, "results": {}, "failed": None, "error": None}
    st.session_state.run = run  # saved up front so finished steps survive a failure

    for key, title, _ in STEPS:
        draw_tracker(slot, run["results"], running=key)
        try:
            with st.spinner(f"{title} step in progress…"):
                run["results"][key] = RUNNERS[key](topic, run["results"])
        except Exception as exc:
            run["failed"] = key
            run["error"] = f"{title} step failed: {exc}"
            break


def use_example(text):
    st.session_state.topic = text


def show_results(run):
    results = run["results"]

    if run["error"]:
        st.error("The pipeline stopped. Completed steps are shown below.")
        st.code(run["error"], language=None, wrap_lines=True)

    if not results:
        return

    st.subheader("Results")
    st.caption(f"Topic: {run['topic']}")
    report_tab, review_tab, sources_tab = st.tabs(["📝 Report", "🧐 Review", "🔍 Research notes"])

    with report_tab:
        if "writer" in results:
            slug = re.sub(r"[^a-z0-9]+", "-", run["topic"].lower()).strip("-")[:50] or "report"
            st.download_button("Download report (.md)", results["writer"],
                               file_name=f"{slug}.md", mime="text/markdown", icon="⬇️")
            with st.container(border=True):
                st.markdown(results["writer"])
        else:
            st.info("No report was produced.")

    with review_tab:
        if "critic" in results:
            score = re.search(r"Score:\W*(\d+(?:\.\d+)?)\s*/\s*10", results["critic"])
            if score:
                st.metric("Critic score", f"{score.group(1)} / 10")
            with st.container(border=True):
                st.markdown(results["critic"])
        else:
            st.info("No review was produced.")

    with sources_tab:
        for key, label in (("search", "Search results"), ("reader", "Scraped content")):
            if key in results:
                with st.expander(label):
                    st.markdown(results[key])


st.session_state.setdefault("run", None)

st.markdown(CSS, unsafe_allow_html=True)
st.title("🔬 Research Assistant")
st.write("Enter a topic. Four AI steps search the web, read a source, write a report and review it.")

with st.form("research"):
    topic = st.text_input("Research topic", key="topic",
                          placeholder="e.g. The impact of AI on the job market in 2026")
    submitted = st.form_submit_button("Start research", type="primary", width="stretch")

st.caption("Or start from an example:")
for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES):
    column.button(example, on_click=use_example, args=(example,), width="stretch")

tracker = st.empty()

if submitted:
    if topic.strip():
        run_pipeline(topic.strip(), tracker)
    else:
        st.warning("Enter a research topic first.")

run = st.session_state.run
draw_tracker(tracker, run["results"] if run else {}, failed=run["failed"] if run else None)

if run:
    show_results(run)

st.markdown('<div class="footer">Developed by Shimul</div>', unsafe_allow_html=True)
