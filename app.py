from flask import Flask, jsonify, render_template, request
from search import summarize_query

app = Flask(__name__)


def run_answer_flow(query, camera_note=''):
    query = query.strip()
    camera_note = camera_note.strip()
    if not query:
        return None, [], 'Ask a question first.'

    try:
        answer, sources = summarize_query(query, context=camera_note)
    except Exception as exc:
        return None, [], f'WebLearner could not complete that search: {exc}'

    return answer, sources, None


@app.route('/', methods=['GET', 'POST'])
def index():
    query = ''
    camera_note = ''
    answer = None
    sources = []
    error = None

    if request.method == 'POST':
        query = request.form.get('query', '').strip()
        camera_note = request.form.get('camera_note', '').strip()
        answer, sources, error = run_answer_flow(query, camera_note)

    initial_data = {
        'query': query,
        'camera_note': camera_note,
        'answer': answer,
        'sources': sources,
        'error': error,
    }
    return render_template(
        'index.html',
        query=query,
        camera_note=camera_note,
        answer=answer,
        sources=sources,
        error=error,
        initial_data=initial_data,
    )


@app.post('/api/ask')
def ask_api():
    payload = request.get_json(silent=True) or {}
    query = str(payload.get('query', '')).strip()
    camera_note = str(payload.get('camera_note', '')).strip()

    answer, sources, error = run_answer_flow(query, camera_note)
    if error:
        return jsonify({'error': error, 'answer': answer, 'sources': sources}), 400

    return jsonify({'query': query, 'camera_note': camera_note, 'answer': answer, 'sources': sources})


if __name__ == '__main__':
    app.run(debug=True, use_reloader=False)
