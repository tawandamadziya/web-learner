import requests
from ddgs import DDGS
from bs4 import BeautifulSoup
from summarizer import build_summary

HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0 Safari/537.36'
}


def web_search(query, max_results=5):
    try:
        with DDGS() as ddgs:
            results = ddgs.text(query, region='wt-wt', safesearch='moderate', max_results=max_results)
    except Exception:
        return []

    if not results:
        return []
    return [{'title': item.get('title', ''), 'url': item.get('href', ''), 'snippet': item.get('body', '')} for item in results]


def fetch_page_text(url):
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        resp.raise_for_status()
    except requests.RequestException:
        return ''

    soup = BeautifulSoup(resp.text, 'html.parser')
    
    # Remove unwanted elements
    for tag in soup(['script', 'style', 'noscript', 'header', 'footer', 'nav', 'aside', 'table', 'ul', 'ol']):
        tag.decompose()
    
    # Try to find main content areas
    main_content = None
    for selector in ['main', '.mw-content-container', '.content', '#content', 'article', '.post-content']:
        main_content = soup.select_one(selector)
        if main_content:
            break
    
    if not main_content:
        main_content = soup
    
    # Extract text from paragraphs, headings, and code blocks
    text_elements = main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'pre', 'code'])
    if not text_elements:
        # Fallback: get all text from the main content
        text = main_content.get_text(separator=' ', strip=True)
    else:
        text = ' '.join(el.get_text(separator=' ', strip=True) for el in text_elements if len(el.get_text(strip=True)) > 10)
    
    # Clean up extra whitespace
    text = ' '.join(text.split())
    
    # Limit text length to avoid overly long summaries
    return text[:10000] if len(text) > 10000 else text


def summarize_query(query, context=''):
    search_results = web_search(query, max_results=6)
    documents = []

    for item in search_results:
        doc = {'title': item['title'], 'url': item['url'], 'snippet': item['snippet']}
        if item['url']:
            text = fetch_page_text(item['url'])
            if text:
                doc['text'] = text
            elif item['snippet']:
                doc['text'] = item['snippet']
        elif item['snippet']:
            doc['text'] = item['snippet']

        if doc.get('text'):
            documents.append(doc)

    if not documents:
        return ('No live web content could be retrieved for this query.', [])

    summary = build_summary(query, documents, max_sentences=4, context=context)
    sources = [
        {
            'title': doc['title'],
            'url': doc['url'],
            'snippet': doc.get('snippet', ''),
        }
        for doc in documents[:5]
    ]
    return (summary, sources)
