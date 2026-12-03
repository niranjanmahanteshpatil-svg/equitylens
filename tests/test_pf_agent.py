"""Quick test of personal finance agent intent and number extraction."""
import sys
sys.path.insert(0, '.')
from agents.personal_finance import respond

tests = [
    ('EMI',          'Calculate EMI for a 5 lakh loan at 8.5% for 5 years'),
    ('SIP FV',       'What will 5000 monthly SIP at 12% for 10 years grow to?'),
    ('Budget',       'I earn 40000 monthly help me budget'),
    ('Explain SIP',  'What is SIP?'),
    ('Real return',  'My investment returns 10% but inflation is 6% what is my real return?'),
    ('Reverse SIP',  'How much SIP monthly to reach 50 lakh in 15 years at 12%?'),
    ('Compound',     'Calculate compound interest on 1 lakh at 7% for 10 years monthly'),
    ('CAGR',         'Investment grew from 1 lakh to 2 lakh in 7 years what is CAGR?'),
]

for label, query in tests:
    r = respond(query)
    intent = r['intent']
    calc   = r['calculator_used']
    needs  = r['needs_more_info']
    status = 'OK' if (calc or intent.startswith('explain')) else ('NEEDS-INFO' if needs else 'UNKNOWN')
    print(f'[{status:10}] {label:15} intent={intent}, calc={calc}')
