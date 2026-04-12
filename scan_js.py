import re

with open('templates/index.html', 'r', encoding='utf-8') as f:
    c = f.read()

# Get all function definitions
defined = set(re.findall(r'function\s+(\w+)', c))
print('Defined functions:', len(defined))

# Get all onclick handlers  
onclick = set(re.findall(r'onclick="(\w+)', c))
print('Onclick handlers:', len(onclick))

# Find missing
missing = onclick - defined
print('Missing functions:', missing)