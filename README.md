# WebLearner

A prototype ChatGPT-like assistant that augments answers with live web search results.

## What it does
- uses DuckDuckGo search to retrieve the top results for a query
- scrapes page text from the most relevant results
- scores and summarizes the most consistent information into a single response
- shows sources so you can verify outputs
- supports browser voice input and read-aloud answers
- supports browser camera preview and snapshots for visual notes

## Why this approach
This is a simple retrieval-augmented answer builder, not a full language model training system.
It uses search results as the knowledge source and then builds concise answers from live data.
Camera frames stay in the browser; describe the frame in the visual note field if you want it used as answer context.

## Setup

1. Create a Python environment:

```bash
python -m venv venv
venv\Scripts\activate
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

## Run

```bash
python app.py
```

Then open `http://127.0.0.1:5000` in your browser.

Voice and camera controls work best on `localhost` or HTTPS because browsers restrict media APIs on insecure origins.

## Notes
- If you need a key-based search API instead, swap the search backend in `search.py`.
- Scraping public pages may be subject to terms of service. Use responsibly.
