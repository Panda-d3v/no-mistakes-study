"""HTTP transport; every completed response is retained before extraction."""
import json
import time
import urllib.request
import urllib.error

class TransportFailure(RuntimeError):
    pass

class Ollama:
    def __init__(self, url='http://localhost:11434', timeout=600):
        self.url = url.rstrip('/')
        self.timeout = timeout

    def request_bytes(self, path, body=None):
        req = urllib.request.Request(self.url + path,
            data=None if body is None else json.dumps(body).encode(),
            headers={'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            raw = e.read()
            raise TransportFailure(f'HTTP {e.code}: {raw.decode(errors="replace")}') from e
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            raise TransportFailure(f'{type(e).__name__}: {e}') from e

    def request(self, path, body=None):
        return json.loads(self.request_bytes(path, body))

    def chat_body(self, config, messages, seed):
        return dict(model=config['model'], messages=messages, think=config['think'], stream=False,
                    options={**config['options'], 'seed': seed})

    def identity(self, model):
        tags = self.request('/api/tags')['models']
        rows = [m for m in tags if m.get('name') == model or m.get('model') == model]
        if len(rows) != 1 or not rows[0].get('digest'):
            raise RuntimeError(f'Model {model} not installed with a unique digest')
        return dict(model_name=model, model_digest=rows[0]['digest'], tag=rows[0],
                    show=self.request('/api/show', {'model': model}), version=self.request('/api/version'))

    def digest(self, model):
        tags = self.request('/api/tags')['models']
        rows = [m for m in tags if m.get('name') == model or m.get('model') == model]
        if len(rows) != 1:
            raise RuntimeError('Model identity unavailable')
        return rows[0]['digest']
