"""Run only the checkout examples shipped with the application."""
from review import FIXED,CASES,START

def count(source,verified=False):
    if source not in (FIXED,START,*CASES.values()):
        raise ValueError('Built-in fixtures only')
    class Gateway:
        calls=0
        def charge(self,order_id):
            self.calls+=1
            return 'fake receipt'
    gateway=Gateway()
    paid={}
    namespace={'__builtins__':{}}
    # The only inputs are the source constants defined in review.py.
    exec(source,namespace)
    for _ in range(2):
        namespace['charge']('example-order',paid,gateway,verified)
    return gateway.calls
