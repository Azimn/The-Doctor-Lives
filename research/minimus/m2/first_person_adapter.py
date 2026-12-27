"""Pinned reference differential: native return values, no fallback on failure."""
import contextlib,ctypes as C,importlib,sys,types
from unittest.mock import patch
from test_first_person import Native,verify,OUT_OK

@contextlib.contextmanager
def installed(root,lib,counts):
    verify(root)
    from doctor_lives import first_person_governance as g,tower_ipseity as ti
    for name in ('cognition','mnemosyne_reconstruction','small_tower','mnemosyne_pilot'):
        importlib.import_module('doctor_lives.'+name)
    original_first=g.first_person_line;original_require=types.FunctionType(g.require_subject_line.__code__,dict(g.require_subject_line.__globals__));original_output=g.admissible_output;original_prefix=ti._FIRST
    n=Native(lib);prefix=n.dll.minimus_fp_prefix;prefix.argtypes=[C.c_void_p,C.c_void_p,C.c_size_t];prefix.restype=C.c_int
    def project(text,strict):
        fn=original_require if strict else original_first
        if type(text) is not str:raise ValueError('Subject content must be natural language')
        b=text.encode('utf8');v=n.project(b,strict)
        try:expected=fn(text)
        except ValueError:expected=-1
        except PermissionError:expected=-2
        if v!=expected:raise AssertionError('native first-person projection mismatch')
        counts['require' if strict else 'project']+=1
        if v==-1:raise ValueError('Subject content must be natural language')
        if v==-2:raise PermissionError('Unsafe conscious decision context')
        if not isinstance(v,str):raise RuntimeError('native projection failed')
        return v
    def first(text):return project(text,False)
    def require(text):return project(text,True)
    def output(text):
        if type(text) is not str:return False
        flags=n.flags(text.encode('utf8'))
        if flags<0:raise PermissionError('unsupported native lexical input')
        result=bool(flags&OUT_OK);assert result==original_output(text);counts['output']+=1;return result
    class Prefix:
        def match(self,text):
            b=text.encode('utf8');r=prefix(n.ctx,b,len(b))
            if r<0:raise PermissionError('unsupported native prefix input')
            assert bool(r)==bool(original_prefix.match(text));counts['prefix']+=1;return bool(r)
    replacements={original_first:first,g.require_subject_line:require,original_output:output}
    try:
        with contextlib.ExitStack() as stack:
            for module in list(sys.modules.values()):
                if module and getattr(module,'__name__','').startswith('doctor_lives.'):
                    for name,value in list(vars(module).items()):
                        if isinstance(value,types.FunctionType) and value in replacements:stack.enter_context(patch.object(module,name,replacements[value]))
            stack.enter_context(patch.object(ti,'_FIRST',Prefix()))
            yield
    finally:n.close()
