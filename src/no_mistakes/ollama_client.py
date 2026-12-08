"""HTTP transport; every completed response is retained before extraction."""
import json
import time
import urllib.request
import urllib.error
import http.client
import urllib.parse

class TransportFailure(RuntimeError):
    pass


class IncompleteStream(TransportFailure):
    pass


class StreamProtocolError(RuntimeError):
    pass

class RuntimeChanged(RuntimeError):
    pass


class StreamAccumulator:
    """Join only like-named API fields. Raw packets remain the source artifact."""
    def __init__(self):
        self.pending=b'';self.thinking=[];self.content=[];self.final=None;self.model=None
        self.packets=0;self.role=None
        self.thinking_characters=0;self.answer_characters=0

    def feed(self, data):
        self.pending+=data
        while b'\n' in self.pending:
            line,self.pending=self.pending.split(b'\n',1)
            self._line(line)

    def _line(self, line):
        if not line.strip():return
        if self.final is not None:
            raise StreamProtocolError('Data after terminal stream packet')
        try:packet=json.loads(line)
        except (ValueError,UnicodeError) as e:
            raise StreamProtocolError(f'Malformed stream JSON: {e}') from e
        if not isinstance(packet,dict):raise StreamProtocolError('Stream packet must be an object')
        if packet.get('error'):
            raise TransportFailure(f'Ollama stream error: {packet["error"]}')
        if type(packet.get('done')) is not bool:
            raise StreamProtocolError('Stream packet lacks boolean done')
        model=packet.get('model')
        if model:
            if self.model is not None and model!=self.model:
                raise StreamProtocolError('Model changed within stream')
            self.model=model
        message=packet.get('message',{})
        if not isinstance(message,dict):raise StreamProtocolError('Invalid streamed message')
        role=message.get('role')
        if role:
            if role!='assistant':raise StreamProtocolError('Unexpected streamed message role')
            self.role=role
        for field,target in [('thinking',self.thinking),('content',self.content)]:
            value=message.get(field,'')
            if not isinstance(value,str):raise StreamProtocolError(f'Invalid streamed {field}')
            target.append(value)
            if field=='thinking':self.thinking_characters+=len(value)
            else:self.answer_characters+=len(value)
        self.packets+=1
        if packet['done']:self.final=packet

    def finish(self):
        if self.pending:
            try:json.loads(self.pending)
            except (ValueError,UnicodeError) as e:
                raise IncompleteStream('Unterminated stream JSON frame') from e
            self._line(self.pending);self.pending=b''
        if self.final is None:raise IncompleteStream('Stream ended without done:true')
        result=dict(self.final)
        # Both fields include deltas from the terminal packet, if it has any.
        result['message']={**self.final.get('message',{}),'role':self.role or 'assistant',
                           'thinking':''.join(self.thinking),'content':''.join(self.content)}
        if self.model:result['model']=self.model
        return result


def parse_response(raw, stream=False):
    if not stream:return json.loads(raw)
    accumulator=StreamAccumulator();accumulator.feed(raw)
    return accumulator.finish()

class Ollama:
    def __init__(self, url='http://localhost:11434', timeout=600):
        self.url = url.rstrip('/')
        self.timeout = timeout

    def pin_runtime(self, identity):
        self.pinned_identity=identity

    def check_runtime(self):
        identity=getattr(self,'pinned_identity',None)
        if identity is None:return None  # Low-level synthetic clients may be unpinned.
        current=self.identity(identity['model_name'])
        if any(current[k]!=identity[k] for k in ('model_digest','show','version')):
            raise RuntimeChanged('Ollama version, model digest or model configuration changed; '
                                 'start a separate experiment. Captured artifacts are retained.')
        return {'checked_at':time.time(),'model_digest':current['model_digest'],'version':current['version']}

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

    def iter_response_bytes(self, path, body):
        """Yield actual HTTP body bytes with an overall deadline, not a new timeout per token."""
        url=urllib.parse.urlsplit(self.url+path)
        connection_type=http.client.HTTPSConnection if url.scheme=='https' else http.client.HTTPConnection
        connection=connection_type(url.hostname,url.port,timeout=self.timeout)
        deadline=time.monotonic()+self.timeout
        try:
            connection.request('POST',url.path+('?' + url.query if url.query else ''),
                               body=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
            sock=connection.sock
            response=connection.getresponse()
            if response.status>=400:
                raise TransportFailure(f'HTTP {response.status}: {response.read().decode(errors="replace")}')
            while True:
                if response.isclosed():break
                remaining=deadline-time.monotonic()
                if remaining<=0:raise TransportFailure('Overall streaming request deadline exceeded')
                # Keep a reference before getresponse: Connection:close may detach it.
                sock.settimeout(remaining)
                chunk=response.read1(65536)
                if not chunk:break
                yield chunk
        except http.client.IncompleteRead as e:
            if e.partial:yield e.partial
            raise TransportFailure(f'IncompleteRead: {e}') from e
        except (OSError,http.client.HTTPException) as e:
            raise TransportFailure(f'{type(e).__name__}: {e}') from e
        finally:
            connection.close()

    def chat_body(self, config, messages, seed):
        return dict(model=config['model'], messages=messages, think=config['think'], stream=config['stream'],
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
