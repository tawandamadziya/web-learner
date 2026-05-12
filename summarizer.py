import re
import math
from collections import Counter

STOPWORDS = {
    'the', 'and', 'is', 'in', 'to', 'of', 'a', 'for', 'that', 'with', 'on', 'as', 'are', 'it', 'by', 'from',
    'this', 'be', 'or', 'an', 'at', 'your', 'can', 'which', 'its', 'about', 'into', 'their', 'will', 'use'
}


def clean_text(text):
    # Remove citations like [2], [14], etc.
    text = re.sub(r'\[\d+\]', '', text)
    # Remove mathematical expressions in curly braces
    text = re.sub(r'\{[^}]*\}', '', text)
    # Remove LaTeX-style expressions
    text = re.sub(r'\\[^\\]*', '', text)
    # Clean up extra whitespace
    return re.sub(r'\s+', ' ', text).strip()


def split_sentences(text):
    # Split on sentence endings but be careful with abbreviations
    sentences = re.split(r'(?<=[.!?])\s+', text)
    # Filter out very short sentences and clean them
    cleaned_sentences = []
    for s in sentences:
        s = s.strip()
        # Skip if too short or looks like a citation/list item
        if len(s) > 30 and not re.match(r'^\d+\.?\s*$', s) and not s.startswith('['):
            cleaned_sentences.append(s)
    return cleaned_sentences


def tokenize(text):
    return re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())


def sentence_score(sentence, freq):
    words = tokenize(sentence)
    if not words:
        return 0.0
    score = sum(freq.get(word, 0) for word in words)
    return score / math.sqrt(len(words))


def build_summary(query, documents, max_sentences=3, context=''):
    # Check if query is asking for code
    is_code_query = any(keyword in query.lower() for keyword in ['code', 'python', 'print', 'function', 'script', 'program'])
    
    # Check if it's a "what is" question
    is_what_is_question = query.lower().startswith('what is')
    
    # For simple factual questions, use search snippets directly
    if is_what_is_question and not is_code_query and documents and 'snippet' in documents[0]:
        # Look for direct answers in snippets
        for doc in documents:
            snippet = doc.get('snippet', '')
            if snippet and any(word in snippet.lower() for word in ['is the', 'is a ', 'is an']):
                # Extract the relevant part
                sentences = split_sentences(snippet)
                for sent in sentences:
                    if len(sent) < 150 and any(word in sent.lower() for word in ['is the', 'is a ', 'is an']):
                        return f"Answer based on top web sources:\n\n{sent}"
    
    # Extract query and camera-note keywords for relevance scoring
    scoring_query = f'{query} {context}'.strip()
    query_tokens = set(tokenize(scoring_query.lower()))
    
    corpus = ' '.join(clean_text(doc['text']) for doc in documents)
    tokens = tokenize(corpus)
    word_counts = Counter(token for token in tokens if token not in STOPWORDS)

    sentences = []
    for doc_index, doc in enumerate(documents):
        for sent in split_sentences(doc['text']):
            # Adjust length filter for code queries
            min_len = 15 if is_code_query else 20
            if len(sent) < min_len or len(sent) > 400:
                continue
            
            # Calculate relevance to query
            sent_tokens = set(tokenize(sent.lower()))
            query_overlap = len(query_tokens.intersection(sent_tokens))
            relevance_score = query_overlap / len(query_tokens) if query_tokens else 0
            
            # Bonus for code-like content if it's a code query
            code_bonus = 0
            if is_code_query:
                if 'print(' in sent or 'def ' in sent or ('=' in sent and ' ' in sent):
                    code_bonus = 3  # High bonus for code
                elif any(char in sent for char in ['(', ')', '=', ':', '"', "'"]):
                    code_bonus = 1  # Smaller bonus for code-like syntax
            
            # For "what is" questions, heavily favor direct definitions
            what_is_bonus = 0
            if is_what_is_question and not is_code_query:
                if ':' in sent and len(sent.split(':')[0].strip()) < 50:
                    what_is_bonus = 3  # High bonus for definition-style sentences
                elif any(phrase in sent.lower() for phrase in ['is the', 'is a ', 'is an']):
                    what_is_bonus = 2  # Bonus for sentences with "is the/a/an"
            
            # Combine frequency score with relevance and bonuses
            freq_score = sentence_score(sent, word_counts)
            combined_score = freq_score + (relevance_score * 2) + code_bonus + what_is_bonus
            
            sentences.append({
                'sentence': sent, 
                'score': combined_score,
                'relevance': relevance_score,
                'doc_index': doc_index,
                'sentence_index': len(sentences),
            })

    # Sort by combined score and take top sentences
    top_sentences = sorted(sentences, key=lambda item: item['score'], reverse=True)[:max_sentences]
    
    # For code queries, prioritize sentences with actual code
    if is_code_query:
        code_sentences = [s for s in top_sentences if 'print(' in s['sentence'] or 'def ' in s['sentence']]
        if code_sentences:
            top_sentences = code_sentences[:1]  # Take just the best code sentence
    
    # Sort back to maintain some logical flow
    top_sentences = sorted(top_sentences, key=lambda item: (item['doc_index'], item['sentence_index']))

    if not top_sentences:
        return 'No useful summary could be generated from the available sources.'

    # Create a more coherent summary
    summary_parts = []
    for i, item in enumerate(top_sentences):
        sent = item['sentence']
        # Clean up the sentence
        sent = re.sub(r'^[^\w]*', '', sent)  # Remove leading punctuation
        if not sent.endswith(('.', '!', '?')):
            sent += '.'
        summary_parts.append(sent)

    summary = ' '.join(summary_parts)
    summary = re.sub(r'\s+', ' ', summary).strip()
    
    # For code queries, try to extract just the code part
    if is_code_query:
        # Look for print statements across all sentences
        all_text = ' '.join([item['sentence'] for item in top_sentences])
        code_match = re.search(r'print\s*\(\s*["\'][^"\']*["\']\s*\)', all_text)
        if code_match:
            return f"Answer based on top web sources:\n\n{code_match.group()}"
        
        # Fallback: look for any line that looks like code
        for item in top_sentences:
            sent = item['sentence'].strip()
            if sent.startswith('print(') or 'print(' in sent:
                # Extract just the print statement
                lines = sent.split('\n')
                for line in lines:
                    if 'print(' in line and len(line.strip()) < 100:
                        return f"Answer based on top web sources:\n\n{line.strip()}"
    
    # For "what is" questions, try to find a direct definition
    if is_what_is_question and not is_code_query:
        # Look for sentences with colons (definitions)
        definition_sentences = [s for s in top_sentences if ':' in s['sentence'] and len(s['sentence'].split(':')[0].strip()) < 50]
        if definition_sentences:
            # Return just the definition part
            sent = definition_sentences[0]['sentence']
            parts = sent.split(':', 1)
            if len(parts) == 2:
                definition = parts[1].strip()
                if len(definition) < 200:  # Keep it concise
                    return f"Answer based on top web sources:\n\n{parts[0].strip()}: {definition}"
    
    # Ensure reasonable length
    if len(summary) > 1000:
        summary = summary[:1000] + '...'
    
    return f"Answer based on top web sources:\n\n{summary}"
