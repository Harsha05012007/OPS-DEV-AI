"""Exercise the synthetic payment function only. Never load a supplied repository."""
from review import FIXED,CASES,START,demo
from engine import Store,review

from gateway import count

def main():
    cases=demo()
    db=Store(':memory:')
    for name,action,expected in [('removed','review','No memory'),('removed','capture','Review'),
        ('narrowed','review','Review'),('narrowed','false_alarm','Quiet'),('removed','review','Review'),
        ('unsafe','review','Review'),('unsafe','false_alarm','Review'),('moved','review','Quiet'),('unknown','review','Quiet')]:
        r=review(db,cases[name],action)
        print(f"{name:11} {action:12} {r['status']}")
        if r['status']!=expected:
            raise SystemExit('Unexpected decision')
    print('Synthetic gateway calls for two submissions of the same order')
    for label,code,expected in [('fixed',FIXED,1),('removed',START,2),('moved',CASES['moved'],1),('covered (unverified)',CASES['narrowed'],0),('uncovered (unverified)',CASES['unsafe'],2)]:
        observed=count(code)
        print(label,observed)
        if observed!=expected:
            raise SystemExit('Unexpected gateway call count')
    if count(CASES['narrowed'],True)!=1: raise SystemExit('Verified replay failed')
    print('covered (verified)',1)
    db.db.close()
if __name__=='__main__':
    main()
