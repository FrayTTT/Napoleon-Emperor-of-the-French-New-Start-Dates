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
assert effects.count('change_max_raw_material_workers = 1')==effects.count('is_full_expanded_rgo = no')==10
steps=[tuple(map(int,m)) for m in re.findall(r'population >= (\d+) rgo_level < (\d+)',effects)]
for pop,goal in [(0,0),(1,1),(8,2),(20,4),(40,8),(80,10)]:
    for level in range(12):
        for cap in range(level,12):
            current=level
            for minimum,target in steps:
                if pop>=minimum and current<target and current<cap:current+=1
            assert current==max(level,min(goal,cap))
assert 'tc_setup_economy = yes' in action.split('monthly_country_pulse =')[1]
assert 'add_gold' not in effects
assert effects.count('set_variable = tc_fiscal_06')==1
assert 'NOT = { has_variable = tc_fiscal_06 }' in action.split('monthly_country_pulse =')[1]
for tag,floor in [('HAB','0.77'),('GBR','0.43')]:
    district='tc_'+tag.lower()+'_district'
    block=effects.split('set_variable = tc_fiscal_06')[1].split('limit = { tag = '+tag+' }')[1].split('every_owned_location = {')[1].split('\n            }')[0]
    assert 'continent = continent:europe' in block and district in block
    assert 'local_control < '+floor in block and 'value = '+floor+' subtract = local_control' in block
    assert 'remove_location_modifier = '+district in action and district+' = {' in modifiers
    assert all('NOT = { tag = '+tag+' }' in line for line in action.splitlines() if 'monthly_balance < 0' in line)
buildings=read(setup/'07_cities_and_buildings.txt')
towns=set(re.findall(r'(\w+) = \{ rank = ',buildings))
template=read(out/'in_game/common/town_setups/tc1805.txt')
updated=dict(re.findall(r'(?ms)^tc1805_(\w+) = \{(.*?)^\}',template))
assert set(updated)==set(re.findall(r'town_setup = tc1805_(\w+)',buildings))
assert all('grand_marketplace = ' in body for body in updated.values())
assert 'grand_marketplace = 4' in updated['paris']
check(re.findall(r'(?m)^\t(\w+) = ',template),definitions('building_types'))
print('Modern markets:',len(updated))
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
assert 'end_date = 1850.12.31' in read(out/'main_menu/common/bookmarks/coalition.txt')
assert 'END_DATE = "1850.12.31"' in read(out/'loading_screen/common/defines/zz_tc1805.txt')
institutions=set(re.findall(r'(\w+) = \{ active = yes birth_place',read(setup/'02_core.txt')))
ages={}
for p in (game/'in_game/common/institution').glob('age_*_institutions.txt'):
    ages.update({k:int(p.name[4]) for k in re.findall(r'(?m)^(\w+)\s*=\s*\{',read(p))})
assert len(institutions)==18 and set(ages)==institutions
assert {'new_world','confessionalism'}<=institutions
coverage={l:set(re.findall(r'(\w+) = yes',body)) for l,body in re.findall(r'(?m)^\t(\w+) = \{([^}]*)\}',read(setup/'08_institutions.txt'))}
geo=read(game/'in_game/map_data/definitions.txt')
owned={l for ls in re.findall(r'own_control_\w+ = \{([^}]*)\}',read(setup/'10_countries.txt')) for l in ls.split()}
world=read(setup/'10_countries.txt')
tur=re.search(r'(?ms)^\t\tTUR = \{(.*?)^\t\t\}',world)[1]
exceptions={l for ls in re.findall(r'own_control_\w+ = \{([^}]*)\}',tur) for l in ls.split()}
for sub in ['middle_east','north_africa']:
    submap=re.search(r'(?ms)^\t'+sub+r' = \{(.*?)^\t\}',geo)[1]
    exceptions.update(l for group in re.findall(r'\{([^{}]*)\}',submap) for l in group.split())
for continent,limit in [('europe',6),('america',6),('asia',4),('africa',3)]:
    section=re.search('(?ms)^'+continent+r' = \{(.*?)^\}',geo)[1]
    land=owned & {l for group in re.findall(r'\{([^{}]*)\}',section) for l in group.split()}
    assert len(land)>1000
    for l in land:
        found=coverage.get(l,set())
        expected=institutions if l in exceptions else {k for k,n in ages.items() if n<=limit}
        assert found==expected,(l,found^expected)
for town in ['cairo','fez','isfahan','constantinople','sevilla','augsburg','damascus']:
    assert coverage[town]==institutions,town
assert coverage['tereshka']==institutions and 'industrialization' not in coverage['dadu']
region=read(out/'in_game/common/scripted_effects/tc_regions.txt')
start=read(out/'in_game/common/on_action/nsd_start_dates.txt')
check(re.findall(r'(tc_asia_\w+|tc_africa_basic) = yes',start),re.findall(r'(?m)^(\w+) = \{',region))
check(re.findall(r'advance_type:(\w+)',region),definitions('advances'))
assert region.split('\n}')[0].count('research_advance')==23
for tag in ('MOR','TUN','TUR','IRA','TRP','ALG'):
    assert re.search(r'c:'+tag+r' \?= \{\s*nsd_advances_1807_sphere_middle_east = yes',start),tag
qing=action.split('c:QNG ?= {')[1].split('\n}')[0]
asia=region.split('tc_asia_east_asia = {')[1].split('\n}')[0]
for tech in ('conscription_center_advance','napoleonic_warfare','unlock_fusiliers_advance','levee_en_masse_advance'):
    assert tech not in qing+asia,tech
assert 'conscription_center = { tag = QNG' not in buildings
assert sum(map(int,re.findall(r'\b(?:barracks|training_fields) = \{ tag = QNG level = (\d+)',buildings)))==160
assert 'c:QNG ?= { tc_asia_east_asia = yes' in start
assert 'c:ETH ?= { tc_africa_basic = yes }' in start
assert 'tag = QNG NOT = { has_country_modifier = tc_qing_finance }' in effects
assert 'tc_qing_finance = {' in modifiers
from napoleon.checks import verify
verify(out,game)
root=Path(__file__).parent
import datetime
extra={}
for row in read(root/'people_extra.txt').splitlines():
    if not row or row.startswith('#'):continue
    if '|' not in row:
        tag,role,*_=row.split()
        continue
    ident,birth,skill,names=row.split(' ',3)
    assert datetime.date(*map(int,birth.split('.')))<datetime.date(1805,9,1)
    assert ident not in extra and 0<int(skill)<=100
    extra[ident]=(tag,names.split('|'))
assert {r['Country'] for r in csv.DictReader((root/'balance.csv').open())}<={v[0] for v in extra.values()}
hist=read(out/'in_game/common/customizable_localization/country_history.txt')
assert hist.index('tc_history_FRA') < hist.index('country_history_FRA')
for index,lang in enumerate(('russian','english')):
    labels=read(out/f'main_menu/localization/{lang}/coalition_l_{lang}.yml')
    for row in read(root/'history.tsv').splitlines():
        tag,title,*texts=row.split('|')
        assert f'localization_key = tc_history_{tag} ' in hist
        assert f' tc_history_{tag}: "{texts[index]}"' in labels
    for ident,(tag,names) in extra.items():
        assert f' tc_{ident}: "{names[index]}"' in labels
    assert ' nw_tip_quiet: "' in labels
opening=read(out/'in_game/common/on_action/coalition.txt')
assert opening.count('tc_schedule_reserve = yes')==1
assert opening.index('NOT = { has_global_variable = tc_ready }')<opening.index('tc_schedule_reserve = yes')<opening.index('monthly_country_pulse')
from reserves import TIERS
reserve=read(out/'in_game/common/scripted_effects/tc_reserves.txt')
events=read(out/'in_game/events/tc_reserves.txt')
caps=read(out/'main_menu/common/static_modifiers/tc_reserves.txt')
for script in [reserve,events,caps]:
    assert script.count('{')==script.count('}')
assert 'fire_only_once' not in events and 'remove_variable = tc_reserve_target' in events
paid=re.findall(r'limit = \{ ([^\n]+) \}\s+add_gold = 30000\b',reserve)
assert sorted(re.findall(r'tag = (\w+)', ' '.join(paid))) == sorted('FRA GBR HAB RUS PRU SPA TUR QNG SWE IRA'.split())
assert reserve.count('add_gold') == 2 and 'add_gold' not in events+reserve.split('tc_fill_reserve = {')[1]
assert opening.count('tc_schedule_reserve = yes') == 1
assert 'tcreserves.100 days = 31' in reserve and 'min = 0' in reserve
assert 'subtract = { value = max_manpower multiply = manpower_percentage }' in reserve
for n,_ in TIERS:
    assert f'tcreserves.{n} days = 2' in reserve and f'tcreserves.{n} = {{' in events
    assert f'modifier = tc_muster_{n} months = 6' in reserve and f'max_manpower = {n}\n' in caps
    for lang in ['english','russian']:
        assert f' tc_muster_{n}_desc:' in read(out/f'main_menu/localization/{lang}/coalition_l_{lang}.yml')
print('Additional people:',len(extra),'countries:',len({v[0] for v in extra.values()}))
print('Static checks passed. In-game verification still required.')
