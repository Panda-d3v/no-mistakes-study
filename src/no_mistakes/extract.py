"""Parse only. Never import, exec, or repair a generated solution."""
import ast
import re

VERSION = 'ast-single-python-fence-v1'
FENCE = re.compile(r'^```([^\n`]*)\n(.*?)^```[ \t]*(?:\n|$)', re.M | re.S)

def _syntax(code):
    try:
        tree = ast.parse(code)
        compile(tree, '<generated-not-executed>', 'exec')
        return tree, None
    except (SyntaxError, ValueError, TypeError, RecursionError) as e:
        return None, str(e)

def extract(content: str, entry_point: str, expected_signature=None):
    code = content
    tree, err = _syntax(code)
    status = 'raw_python'
    if tree is None:
        blocks = list(FENCE.finditer(content))
        # Multiple blocks of any language, unmatched fences, or an unlabeled
        # fence are ambiguous under this preregistered extraction procedure.
        if len(blocks) == 1 and len(re.findall(r'^```', content, re.M)) == 2 and blocks[0][1].strip().lower() in ('python', 'py'):
            code = blocks[0][2]
            tree, err = _syntax(code)
            status = 'single_python_fence'
        else:
            return dict(code=None, extraction_status='invalid', syntax_valid=False,
                        failure_category='syntax_or_format', error=err, signature_compatible=None)
    if tree is None or not tree.body:
        return dict(code=code, extraction_status='invalid', syntax_valid=False,
                    failure_category='syntax_error', error=err, signature_compatible=None)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == entry_point]
    if not functions:
        return dict(code=code, extraction_status=status, syntax_valid=True,
                    failure_category='missing_function', error=None, signature_compatible=False)
    compatible = expected_signature is None or signature(functions[-1]) == expected_signature
    return dict(code=code, extraction_status=status, syntax_valid=True,
                failure_category=None if compatible else 'incompatible_signature', error=None,
                signature_compatible=compatible)

def signature(node):
    """Call interface only; annotations and default expressions do not change arity."""
    a = node.args
    return dict(posonly=[x.arg for x in a.posonlyargs], args=[x.arg for x in a.args],
                vararg=a.vararg.arg if a.vararg else None,
                kwonly=[x.arg for x in a.kwonlyargs], kwarg=a.kwarg.arg if a.kwarg else None,
                defaults=len(a.defaults), kwdefaults=[x is not None for x in a.kw_defaults])

def prompt_signature(prompt, entry):
    tree = ast.parse(prompt)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == entry]
    if len(nodes) != 1:
        raise ValueError(f'Cannot identify benchmark signature: {entry}')
    return signature(nodes[0])


def restore_extracted(run):
    """Reconstruct missing extracted files from saved raw responses, without inference."""
    from pathlib import Path
    import json
    from .generate import verify_run
    from .storage import run_lock,read_json,atomic_bytes,sha_file
    run=Path(run);restored=0
    with run_lock(run):
        manifest,tasks,jobs=verify_run(run,require_source=False)
        from .ollama_client import parse_response
        for job in jobs:
            rp=run/'raw'/job['job_id']/'record.json'
            if not rp.exists():continue
            r=read_json(rp)
            body=run/r['raw_response_path']
            if sha_file(body)!=r['raw_response_sha256']:raise RuntimeError('Raw checksum mismatch')
            task=tasks[job['task_id']]
            result=extract(parse_response(body.read_bytes(),manifest['config']['stream'])['message']['content'],task['entry_point'],task['signature'])
            code=result.pop('code')
            if any(result[k]!=r[k] for k in result):raise RuntimeError('Extraction rules differ from recorded extraction')
            if r['extracted_code_path']:
                path=run/r['extracted_code_path']
                if not path.exists():atomic_bytes(path,code.encode('utf-8'));restored+=1
                if sha_file(path)!=r['extracted_code_sha256']:raise RuntimeError('Extracted checksum mismatch')
    return dict(restored=restored)
