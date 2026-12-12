"""Static checks against an installed EU5 game directory. Run after build.py."""
from pathlib import Path
import re,sys,csv,collections
game=Path(sys.argv[1]) if len(sys.argv)>1 else Path('D:/SteamLibrary/steamapps/common/Europa Universalis V/game')
out=Path(__file__).resolve().parent/'build/Coalition1805'
setup=out/'main_menu/setup/1805'
def read(p):return p.read_text(encoding='utf-8-sig')
def alltext(directory):
    return '\n'.join(read(p) for p in directory.rglob('*.txt'))
def check(refs,defs):
    missing=set(refs)-set(defs)
    assert not missing,sorted(missing)
def definitions(folder):
    return re.findall(r'(?m)^(\w+)\s*=\s*\{',alltext(game/'in_game/common'/folder))
check(re.findall(r'\b(a_\w+) = \{ strength',read(setup/'27_armies.txt')),definitions('unit_types'))
check(['conscription_center','grand_shipyard','firearms_factory','cannons_factory','textile_mill'],definitions('building_types'))
action=read(out/'in_game/common/on_action/coalition.txt')
check(re.findall(r'advance_type:(\w+)',action),definitions('advances'))
check(re.findall(r'include = "(\w+)"',alltext(setup)+alltext(setup.parent/'templates')),[p.stem for p in (setup.parent/'templates').glob('*.txt')])
characters=read(setup/'05_characters.txt')
ids=re.findall(r'(?m)^\t(\w+) = \{',characters)
assert len(ids)==len(set(ids))
check(re.findall(r'\bleader = (\w+)',read(setup/'27_armies.txt')),ids)
added=characters[characters.index('\ttc_berthier = {'):]
check(re.findall(r'\b(?:spouse|father|mother) = (\w+)',added),ids)
check(re.findall(r'\bdynasty = (\w+)',added),re.findall(r'(?m)^\t(\w+) = \{',read(setup/'04_dynasties.txt')))
check(re.findall(r'\b(?:admiral|general|cabinet)_trait = (\w+)',added),definitions('traits'))
for lang in ['english','russian']:
    labels=read(out/f'main_menu/localization/{lang}/coalition_l_{lang}.yml')
    check(re.findall(r'\bname = (tc_\w+)',characters),re.findall(r'(?m)^ (\w+):',labels))
assert len(list((out/'main_menu/common/bookmarks').glob('*.txt')))==1
assert '1805.9.1' in read(out/'in_game/common/on_action/nsd_start_dates.txt')
assert 'create_union = c:POL' not in read(out/'in_game/common/on_action/nsd_start_dates.txt')
assert not re.search(r'start_date = 180[67]',read(setup/'16_wars.txt'))
effects=read(out/'in_game/common/scripted_effects/tc_economy.txt')
modifiers=read(out/'main_menu/common/static_modifiers/coalition.txt')
for script in [effects,action,modifiers]:
    depth=0
    for token in re.findall('[{}]',script):
        depth+=1 if token=='{' else -1
        assert depth>=0
    assert depth==0
assert 'NOT = { has_variable = tc_economy_initialized }' in effects
assert effects.count('set_variable = tc_economy_initialized')==1
assert effects.count('change_max_raw_material_workers = 1')==effects.count('is_full_expanded_rgo = no')==5
assert 'tc_setup_economy = yes' in action.split('monthly_country_pulse =')[1]
assert 'add_gold' not in effects
buildings=read(setup/'07_cities_and_buildings.txt')
towns=set(re.findall(r'(\w+) = \{ rank = ',buildings))
factories=re.findall(r'(\w+_(?:mill|factory)) = \{ tag = (\w+) level = (\d+) location = (\w+) \}',buildings)
check([t for t,*_ in factories],definitions('building_types'))
work=collections.Counter()
totals=collections.Counter()
seen=set()
for kind,k,n,l in factories:
    if kind=='lumber_mill':continue
    assert int(n)>0 and l in towns and (kind,l) not in seen,(kind,l)
    seen.add((kind,l))
    work[l]+=int(n)*250
    totals[k]+=int(n)
people=dict(re.findall(r'(?ms)^\t(\w+) = \{(.*?)^\t?\}',read(setup/'06_pops.txt')))
for l,need in work.items():
    actual=sum(round(float(n)*1000) for n in re.findall(r'type = laborers size = ([\d.]+)',people[l]))
    assert actual>=need,(l,actual,need)
for row in csv.DictReader((out.parents[1]/'balance.csv').open(encoding='utf8')):
    assert totals[row['Country']]==int(row['New_industrial_levels'])
print('Industrial levels:',sum(totals.values()),'towns:',len(work),'jobs:',sum(work.values()))
print('Static checks passed. In-game verification still required.')
