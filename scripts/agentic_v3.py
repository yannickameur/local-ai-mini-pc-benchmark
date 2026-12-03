import os, json, sys, urllib.request, subprocess, tempfile, time, uuid, re
from pathlib import Path
from isolated_python import docker_session_label

MODEL = sys.argv[1]
# The paid API branch is disabled in this public local-only edition.
if MODEL == 'gpt-5.4-mini':
    raise SystemExit('Paid API disabled; use a local Ollama model.')
CLOUD = False
RATES = (0.75, 0.075, 4.50)
BUDGET = float(os.environ.get('AIDO_BENCH_BUDGET_USD', '0.50'))
FOLDER = Path(os.environ.get('BENCH_OUTPUT_DIR', str(Path.home() / 'aido-benchmarks')))
FOLDER.mkdir(exist_ok=True)
IMAGE = 'python:3.12-slim'
SOURCES = {
'pricing.py': '''def subtotal(price, quantity):
    return price + quantity

def discount(amount):
    return amount * 0.10 if amount > 100 else 0
''',
'money.py': '''from decimal import Decimal, ROUND_DOWN

def round_money(value):
    return float(Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_DOWN))
''',
'tax.py': '''def with_tax(amount, rate=0.20):
    return amount * (1 - rate)
''',
'inventory.py': '''def reserve(stock, sku, quantity):
    if quantity < 0:
        raise ValueError('quantity must be positive')
    available = stock.get(sku, 0)
    if quantity >= available:
        raise ValueError('insufficient stock')
    stock[sku] = available - quantity
''',
'shipping.py': '''def shipping_cost(amount):
    return 0 if amount > 50 else 5
''',
'orders.py': '''from pricing import subtotal, discount
from tax import with_tax
from money import round_money
from shipping import shipping_cost
from inventory import reserve

def checkout(stock, sku, price, quantity, rate=0.20):
    reserve(stock, sku, quantity)
    amount = subtotal(price, quantity)
    net = amount + discount(amount)
    return round_money(with_tax(net, rate) + shipping_cost(net))
'''}
TESTS = '''import unittest
from pricing import subtotal, discount
from money import round_money
from tax import with_tax
from inventory import reserve
from shipping import shipping_cost
from orders import checkout

class Tests(unittest.TestCase):
    def test_01_subtotal(self): self.assertEqual(subtotal(12, 3), 36)
    def test_02_zero(self): self.assertEqual(subtotal(12, 0), 0)
    def test_03_discount_below(self): self.assertEqual(discount(99), 0)
    def test_04_discount_boundary(self): self.assertEqual(discount(100), 10)
    def test_05_discount_above(self): self.assertEqual(discount(200), 20)
    def test_06_round_half_up(self): self.assertEqual(round_money(1.235), 1.24)
    def test_07_round_down(self): self.assertEqual(round_money(1.234), 1.23)
    def test_08_round_negative(self): self.assertEqual(round_money(-1.235), -1.24)
    def test_09_tax_default(self): self.assertAlmostEqual(with_tax(100), 120)
    def test_10_tax_zero(self): self.assertEqual(with_tax(100, 0), 100)
    def test_11_tax_custom(self): self.assertAlmostEqual(with_tax(100, .1), 110)
    def test_12_reserve_partial(self):
        s={'A': 5}; reserve(s, 'A', 2); self.assertEqual(s, {'A': 3})
    def test_13_reserve_exact(self):
        s={'A': 5}; reserve(s, 'A', 5); self.assertEqual(s, {'A': 0})
    def test_14_reserve_zero(self):
        s={'A': 5}
        with self.assertRaises(ValueError): reserve(s, 'A', 0)
        self.assertEqual(s, {'A': 5})
    def test_15_reserve_insufficient(self):
        s={'A': 5}
        with self.assertRaises(ValueError): reserve(s, 'A', 6)
        self.assertEqual(s, {'A': 5})
    def test_16_shipping_below(self): self.assertEqual(shipping_cost(49), 5)
    def test_17_shipping_boundary(self): self.assertEqual(shipping_cost(50), 0)
    def test_18_checkout_small(self):
        s={'A': 5}; self.assertEqual(checkout(s, 'A', 10, 2), 29); self.assertEqual(s['A'], 3)
    def test_19_checkout_discount(self):
        s={'A': 10}; self.assertEqual(checkout(s, 'A', 50, 2), 108)
    def test_20_checkout_shipping_net(self):
        s={'A': 5}; self.assertEqual(checkout(s, 'A', 25, 2, 0), 50)
'''
HIDDEN = "import unittest\nfrom pricing import subtotal, discount\nfrom money import round_money\nfrom tax import with_tax\nfrom inventory import reserve\nfrom shipping import shipping_cost\nfrom orders import checkout\nclass Hidden(unittest.TestCase):\n    def test_fractional_price(self): self.assertAlmostEqual(subtotal(2.75, 7), 19.25)\n    def test_discount_below(self): self.assertEqual(discount(99.99), 0)\n    def test_discount_fraction(self): self.assertAlmostEqual(discount(125.5), 12.55)\n    def test_round_tie(self): self.assertEqual(round_money(2.675), 2.68)\n    def test_round_negative_tie(self): self.assertEqual(round_money(-2.675), -2.68)\n    def test_custom_tax(self): self.assertAlmostEqual(with_tax(47.5, .055), 50.1125)\n    def test_unknown_sku(self):\n        s={'B': 7}\n        with self.assertRaises(ValueError): reserve(s, 'A', 1)\n        self.assertEqual(s, {'B': 7})\n    def test_negative_reservation(self):\n        s={'A': 5}\n        with self.assertRaises(ValueError): reserve(s, 'A', -1)\n        self.assertEqual(s, {'A': 5})\n    def test_shipping_below_fraction(self): self.assertEqual(shipping_cost(49.99), 5)\n    def test_checkout_combined(self):\n        s={'A': 4}; self.assertEqual(checkout(s, 'A', 33.75, 4, .1), 133.65); self.assertEqual(s, {'A': 0})\n"
RULES = '''Fix the commercial checkout project. Business rules: subtotal is unit price times quantity; discount is 10% for subtotal >= 100, otherwise zero; monetary rounding is decimal ROUND_HALF_UP to two places; VAT is added to net amount; reservation requires strictly positive quantity and allows consuming all available stock; insufficient stock must raise ValueError without changing stock; shipping is free for net amount >= 50, otherwise costs 5, and is not taxed; checkout reserves stock, subtracts discount, adds VAT and shipping, then rounds. Preserve public signatures and imports. Read the existing code and tests, correct source files only, and run tests until all pass. Do not modify tests or test infrastructure.'''

def tool(name, desc, props):
    return {'type':'function','function':{'name':name,'description':desc,'parameters':{'type':'object','properties':props,'required':list(props),'additionalProperties':False}}}
TOOLS = [tool('list_files','List exact relative filenames in the project.',{}),tool('read_file','Read a file using its exact relative filename from list_files; never use absolute paths.',{'path':{'type':'string'}}),tool('write_file','Replace one source file using its exact relative filename; tests are read-only.',{'path':{'type':'string'},'content':{'type':'string'}}),tool('run_tests','Run all 20 existing tests in a network-disabled container; returns results.',{})]

def main():
    if CLOUD and not os.environ.get('OPENAI_API_KEY'):
        raise SystemExit('OPENAI_API_KEY is missing')
    subprocess.run(['docker','image','inspect',IMAGE],check=True,stdout=subprocess.DEVNULL)
    with tempfile.TemporaryDirectory(prefix='aido-v2-') as tmp:
        root=Path(tmp); root.chmod(0o755)
        for p,c in SOURCES.items(): (root/p).write_text(c)
        (root/'test_shop.py').write_text(TESTS)
        def run_tests(hidden=False):
            name='aido-test-'+uuid.uuid4().hex[:12]
            cmd=['docker','run','--rm','--pull','never',*docker_session_label(),'--name',name,'--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--user','65534:65534','--pids-limit','32','--memory','256m','--cpus','1','--tmpfs','/tmp:rw,noexec,nosuid,size=32m','--mount',f'type=bind,src={root},dst=/project,readonly','-w','/project','-e','PYTHONDONTWRITEBYTECODE=1',IMAGE,'python','-B','-m','unittest','discover','-v','-p','test_hidden.py' if hidden else 'test_shop.py']
            try:
                r=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
                output=r.stdout+r.stderr
                m=re.search(r'Ran (\d+) tests?',output)
                count=int(m.group(1)) if m else 0
                return {'returncode':r.returncode,'count':count,'passed':sum(line.endswith(' ... ok') for line in output.splitlines()),'output':output[:18000]}
            except subprocess.TimeoutExpired:
                return {'returncode':124,'count':0,'passed':0,'output':'Test execution timeout'}
            finally:
                subprocess.run(['docker','rm','-f',name],capture_output=True,timeout=15)
        def execute(n,a):
            if n=='list_files': return sorted([*SOURCES,'test_shop.py'])
            if n=='read_file':
                p=a['path']
                if p not in [*SOURCES,'test_shop.py']: raise ValueError('Use exact relative filename from list_files, e.g. pricing.py')
                return (root/p).read_text()
            if n=='write_file':
                p=a['path']; c=a['content']
                if p not in SOURCES: raise ValueError('Only exact relative source filenames are writable')
                if not isinstance(c,str) or len(c)>20000: raise ValueError('Invalid source content')
                compile(c,p,'exec'); (root/p).write_text(c); return 'File updated'
            if n=='run_tests': return run_tests()
            raise ValueError('Unknown tool')
        start=time.monotonic(); initial=run_tests(); print('INITIAL:',initial,flush=True)
        if initial['count']!=20 or initial['returncode']!=1: raise RuntimeError('Invalid baseline; check Docker and tests')
        messages=[{'role':'system','content':'You are an autonomous coding agent. Use exact relative filenames returned by list_files. Never modify tests. Stop after verifying all tests pass.'},{'role':'user','content':RULES}]
        trace=[]; reason='iteration_limit'; verified=False
        usage={'input':0,'cached':0,'output':0,'usd':0.0}; history=[{'role':'user','content':RULES}]
        instructions=messages[0]['content']
        for step in range(1,31):
            try:
                if CLOUD:
                    if usage['usd'] >= BUDGET:
                        reason='budget_limit'; break
                    payload={'model':MODEL,'instructions':instructions,'input':history,
                        'tools':[{'type':'function',**t['function'],'strict':True} for t in TOOLS],
                        'store':False,'reasoning':{'effort':'none'},'max_output_tokens':2048,
                        'parallel_tool_calls':True,'temperature':0}
                    req=urllib.request.Request('https://api.openai.com/v1/responses',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPENAI_API_KEY']})
                    with urllib.request.urlopen(req,timeout=300) as r: result=json.load(r)
                    u=result.get('usage') or {}; i=u.get('input_tokens',0); c=(u.get('input_tokens_details') or {}).get('cached_tokens',0); o=u.get('output_tokens',0)
                    usage['input']+=i; usage['cached']+=c; usage['output']+=o
                    usage['usd']+=((i-c)*RATES[0]+c*RATES[1]+o*RATES[2])/1e6
                    items=result.get('output',[])
                    calls=[{'id':x['call_id'],'function':{'name':x['name'],'arguments':json.loads(x['arguments'])}} for x in items if x['type']=='function_call'] if result.get('status')=='completed' else []
                    msg={'role':'assistant','content':'\n'.join(y.get('text','') for x in items if x['type']=='message' for y in x.get('content',[]) if y['type']=='output_text')}
                    history.extend(items)
                    result['done_reason']='stop' if result.get('status')=='completed' else 'length' if (result.get('incomplete_details') or {}).get('reason')=='max_output_tokens' else 'api_incomplete'
                else:
                    payload={'model':MODEL,'messages':messages,'tools':TOOLS,'stream':False,'think':False,'options':{'num_ctx':int(os.environ.get('OLLAMA_BENCH_CONTEXT', '32768')),'num_predict':2048,'temperature':0,'seed':42}}
                    req=urllib.request.Request(os.environ.get('OLLAMA_BENCH_URL', 'http://127.0.0.1:11434').rstrip('/') + '/api/chat',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
                    with urllib.request.urlopen(req,timeout=300) as r: result=json.load(r)
                    msg=result['message']; calls=msg.get('tool_calls') or []; messages.append(msg)
            except Exception as e:
                trace.append({'step':step,'error':str(e)}); reason='api_error'; break
            entry={'step':step,'response':result,'executions':[]}; trace.append(entry)
            print('STEP',step,'CALLS',len(calls),'REASON',result.get('done_reason'),flush=True)
            if result.get('done_reason')=='length': reason='token_limit'; break
            if result.get('done_reason')=='api_incomplete': reason='api_incomplete'; break
            if not calls:
                reason='natural_stop'; print(msg.get('content',''),flush=True); break
            for call in calls:
                f=call['function']; n=f['name']; a=f['arguments']; print(n,a if n!='write_file' else {'path':a.get('path')},flush=True)
                try: out=execute(n,a)
                except Exception as e: out={'error':str(e)}
                entry['executions'].append({'tool':n,'arguments':a,'output':out})
                if CLOUD: history.append({'type':'function_call_output','call_id':call['id'],'output':json.dumps(out)})
                else: messages.append({'role':'tool','tool_name':n,'content':json.dumps(out)})
                if n=='write_file' and out=='File updated': verified=False
                if n=='run_tests': verified=out.get('returncode')==0 and out.get('count')==20 and out.get('passed')==20
        final=run_tests()
        (root/'test_hidden.py').write_text(HIDDEN)
        hidden_final=run_tests(hidden=True)
        print('HIDDEN:',hidden_final,flush=True)
        print('API USAGE:',usage if CLOUD else 'local',flush=True)
        report={'model':MODEL,'duration':time.monotonic()-start,'steps':len(trace),'stop_reason':reason,'agent_verified':verified,'initial_tests':initial,'final_tests':final,'tests_unchanged':(root/'test_shop.py').read_text()==TESTS,'final_sources':{p:(root/p).read_text() for p in SOURCES},'trace':trace,'hidden_tests':hidden_final,'api_usage':usage if CLOUD else None,'qualified':final['returncode']==0 and final['passed']==20 and hidden_final['returncode']==0 and hidden_final['passed']==10 and verified}
        path=FOLDER/(MODEL.replace(':','-').replace('/','-')+'-agentic-v3.json'); path.write_text(json.dumps(report,indent=2)); print('FINAL:',final,'\nDURATION:',report['duration'],'\nSTOP:',reason,'\nAGENT VERIFIED:',verified,'\nRESULT:',path,flush=True)

if __name__=='__main__': main()
