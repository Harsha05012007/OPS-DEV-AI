"""Inspect git objects without checking out, importing or running proposed code."""
import ast
import difflib
import hashlib
import os
import re
import subprocess
import tempfile
from pathlib import Path


class Problem(Exception):
    pass


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()[:24]


def git(root, *args, stdin=None):
    env = {k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
               GIT_LITERAL_PATHSPECS='1', GIT_NO_REPLACE_OBJECTS='1', LC_ALL='C')
    try:
        return subprocess.run(['git', '-c', 'core.hooksPath=/dev/null', '-c', 'commit.gpgSign=false', *args],
            cwd=root, env=env, input=stdin, capture_output=True, check=True, timeout=18,
            encoding='utf-8').stdout
    except (OSError, subprocess.SubprocessError, UnicodeError):
        raise Problem('Git could not read this history. Install Git and use a full, up-to-date local clone.') from None


def guards(code):
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError):
        raise Problem('Could not parse this Python version. No verdict.')
    found = {}
    def scan(nodes, scope=''):
        for fn in nodes:
            if isinstance(fn, ast.ClassDef):
                scan(fn.body, scope + fn.name + '.')
            if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            # Property accessors and overload stubs can share a name with a real
            # implementation. Never treat a setter as a second getter.
            if any((isinstance(d,ast.Attribute) and d.attr in ('setter','deleter','overload'))
                   or (isinstance(d,ast.Name) and d.id=='overload') for d in fn.decorator_list):
                continue
            key = scope + fn.name
            if key in found:
                raise Problem('Ambiguous function definition. No verdict.')
            # Inspect only simple direct guards. Keep their position relative to side effects.
            found[key] = []
            for pos, node in enumerate(fn.body):
                if (isinstance(node, ast.If) and not node.orelse and len(node.body)==1
                        and isinstance(node.body[0], (ast.Return,ast.Raise))):
                    found[key].append((pos, node, ast.dump(node.test), ast.dump(node.body[0])))
    scan(tree.body)
    return found


def changes(before, after):
    prior, current = guards(before), guards(after)
    result = []
    for fn, entries in prior.items():
        if fn not in current:
            continue
        for pos, node, condition, action in entries:
            now = current[fn]
            if any(c == condition and a == action and n <= pos for n,_,c,a in now):
                continue
            # A relocation is ambiguous. Never claim deletion when the same guard exists elsewhere.
            if any(c == condition and a == action for items in current.values() for _,_,c,a in items):
                continue
            kind, signature, covered = 'removed', '', False
            for idx, new, expr, a in now:
                t = new.test
                if (a == action and isinstance(t, ast.BoolOp) and isinstance(t.op, ast.And)
                        and any(ast.dump(x)==condition for x in t.values)):
                    kind, signature = 'narrowed', expr
                    # Only allow a dismissal when the extra boolean precondition is
                    # already enforced immediately before this check.
                    if len(t.values)==2 and ast.dump(t.values[0])==condition and isinstance(t.values[1],ast.Name):
                        covered=any(
                            p==idx-1 and isinstance(earlier.test,ast.UnaryOp)
                            and isinstance(earlier.test.op,ast.Not)
                            and ast.dump(earlier.test.operand)==ast.dump(t.values[1])
                            for p,earlier,_,_ in now)
                    break
            else:
                if any(a==action or c==condition for _,_,c,a in now):
                    continue
            result.append(dict(function=fn, line=node.lineno, kind=kind,
                               fingerprint=digest(fn+condition+action+kind+signature+str(covered)),
                               covered=covered,
                               original=(condition,action)))
    return result


def analyze(root, path, base, head, resolve):
    if not re.fullmatch(r'[a-zA-Z0-9_./-]+\.py', path) or path.startswith(('-', '/')) or '..' in path:
        raise Problem('Unsupported path.')
    def source(rev):
        if int(git(root,'cat-file','-s',rev+':'+path)) > 200000:
            raise Problem('File too large for this demo.')
        return git(root,'show',rev+':'+path)
    old, new = source(base), source(head)
    diff = ''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),n=2))
    hits = []
    for item in changes(old,new)[:8]:
        line = str(item['line'])
        sha = git(root,'blame','--no-textconv','--line-porcelain','-L',line+','+line,base,'--',path).split()[0]
        parents = git(root,'rev-list','--parents','-n','1',sha).split()
        if len(parents)!=2:
            continue
        # Did that commit actually introduce the guard? Avoid crediting a formatting edit.
        if path not in git(root,'diff','--name-only','-z',parents[1],sha,'--',path).split('\0'):
            continue
        original = item.pop('original')
        if git(root,'ls-tree','--name-only',parents[1],'--',path).strip():
            previous = guards(source(parents[1]))
            if any((c,a)==original for _,_,c,a in previous.get(item['function'],[])):
                continue
        evidence = resolve(sha)
        if evidence:
            hits.append(dict(item, commit=sha, path=path, **evidence))
    hits.sort(key=lambda h:h['kind']!='removed')
    return dict(hit=hits[0] if hits else None, diff=diff[:3500], path=path,
                reason='No supported removal with a verified fix and issue. Moves and ambiguous rewrites stay quiet.' if not hits else '')


START = '''def charge(order_id, paid, gateway, verified):
    receipt = gateway.charge(order_id)
    paid[order_id] = receipt
    return receipt
'''
GUARD = '''    if order_id in paid:
        return paid[order_id]
'''
FIXED = START.replace('    receipt =', GUARD+'    receipt =')
CASES = {
    'removed': START,
    'narrowed': FIXED.replace(GUARD, '    if not verified:\n        return None\n'+GUARD.replace('in paid:', 'in paid and verified:')),
    'unsafe': FIXED.replace('in paid:', 'in paid and verified:'),
    'moved': FIXED.replace(GUARD,'    # Check duplicates before contacting the gateway.\n    audit_id = order_id\n'+GUARD),
    'unknown': START,
}
SLUG = 'demo/checkout'
LESSON = 'A retried order was charged twice. Reuse the existing receipt before calling the payment gateway.'
CHECK = 'Submit the same order twice and verify that the gateway receives exactly one charge.'


def demo():
    # Real local Git history, deterministic commit IDs, synthetic issue and PR metadata.
    with tempfile.TemporaryDirectory() as tmp:
        git(tmp,'init','-q')
        def commit(code, message):
            (Path(tmp)/'payment.py').write_text(code)
            git(tmp,'add','payment.py')
            tree = git(tmp,'write-tree').strip()
            data = ('tree '+tree+'\n'+('parent '+parent[0]+'\n' if parent else '')+
                    'author Demo <demo@example.invalid> 1700000000 +0000\n'
                    'committer Demo <demo@example.invalid> 1700000000 +0000\n\n'+message+'\n')
            return git(tmp,'hash-object','-t','commit','-w','--stdin',stdin=data).strip()
        parent = []
        parent.append(commit(START,'Add payment handler'))
        base = commit(FIXED,'Reuse receipt on retry (#52)\n\nFixes #41')
        parent[0] = base
        cases = {}
        for index,(name,code) in enumerate(CASES.items()):
            head = commit(code,'Proposed cleanup '+name)
            def resolve(sha):
                if sha==base and name!='unknown':
                    return dict(issue=41, fix=52, lesson=LESSON, check=CHECK)
            from gateway import count
            replay=dict(original=count(FIXED),unverified=count(code),verified=count(code,True))
            cases[name] = dict(analyze(tmp,'payment.py',base,head,resolve), repo=SLUG,
                               pr=81+index, head=head, synthetic=True, replay=replay)
        return cases
