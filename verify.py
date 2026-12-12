"""Static checks against an installed EU5 game directory. Run after build.py."""
from pathlib import Path
import re,sys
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
print('Static checks passed. In-game verification still required.')
