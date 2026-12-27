"""Regression checks against compiled EU5 files. No running game needed."""
from .actions import ACTIONS
from . import GROUPS, key
import re

def verify(out, game):
    def read(path):
        return path.read_text(encoding='utf-8-sig')
    scripts=[p for p in out.rglob('nw*') if p.suffix in ('.txt','.gui')]
    assert len(scripts)==10, scripts
    scripts.extend(out/f'in_game/common/{folder}/{key}.txt' for folder,key in
                   [('casus_belli','tc_install_claimant'),('wargoals','tc_take_crown'),('peace_treaties','tc_crown_nominee')])
    scripts.append(out/'in_game/common/biases/tc_coronation.txt')
    for p in scripts:
        assert p.read_bytes().startswith(b'\xef\xbb\xbf'),p
        depth=0
        for line in read(p).splitlines():
            for t in re.findall('[{}]',line.split('#',1)[0]):
                depth+=1 if t=='{' else -1
                assert depth>=0,p
        assert depth==0,p
    all_scripts='\n'.join(map(read,scripts))
    common=out/'in_game/common'
    coronation=read(common/'peace_treaties/tc_crown_nominee.txt')
    assert coronation.count('modifier = tc_coronation') == 2
    assert coronation.index('set_new_ruler') < coronation.index('ruler ?= scope:tc_new_monarch') < coronation.index('add_opinion')
    assert 'id = nwars.5 days = 1' in coronation
    followup=read(out/'in_game/events/nw.txt').split('nwars.5 = {')[1]
    for script in (coronation,followup):
        assert 'create_alliance = { target = scope:tc_patron }' in script
        assert 'NOT = { is_allied_with = { target = scope:tc_patron } }' in script
    assert 'NOT = { is_at_war_with = scope:tc_patron }' in followup
    bias=read(common/'biases/tc_coronation.txt')
    assert all(x in bias for x in ('value = 100','max = 100','yearly_decay = 2'))
    effects=read(common/'scripted_effects/nw.txt')
    mods=read(out/'main_menu/common/static_modifiers/nw.txt')
    defined=set(re.findall(r'(?m)^(nw_\w+) = \{',mods))
    references=set(re.findall(r'(?:has_country_modifier|remove_country_modifier|modifier) = (nw_\w+)',all_scripts))
    assert references==defined, references^defined
    assert not re.search(r'(?:has_country_modifier|remove_country_modifier|modifier) = \w+ =',all_scripts)
    cleanup=effects.split('nw_clear = {')[1].split('nw_join_attacker = {')[0]
    assert set(re.findall(r'remove_country_modifier = (nw_\w+)',cleanup))==defined-{'nw_member'}
    strip=effects.split('nw_strip_authority = {')[1]
    assert set(re.findall(r'remove_country_modifier = (nw_\w+)',strip))=={k for k in defined if k.startswith('nw_authority_')}
    assert 'ruler ?= character:fra_napoleon_1799' in all_scripts
    assert 'ruler = fra_napoleon_1799' in read(out/'main_menu/setup/1805/10_countries.txt')
    for name,(rows,fields) in GROUPS.items():
        assert all(a[0]>b[0] for a,b in zip(rows,rows[1:]))
        for threshold,*stats in rows:
            k=key(name,threshold)
            assert f'var:nw_{name} >= {threshold} ' in effects
            if any(stats):
                assert effects.count('modifier = '+k+' years = -1')==1,k
                body=mods.split(k+' = {')[1].split('\n}')[0]
                for field,value in zip(fields,stats,strict=True):
                    if value:assert f'{field} = {value}\n' in body+'\n'
    assert 'var:nw_fighting > 0 var:nw_ratio >= 1.25' in effects
    assert 'nw_emperor = yes var:nw_authority >= 80' in effects
    assert 'name = nw_authority value = 85' in effects
    assert 'name = nw_cooldown value = 6' in effects
    assert 'name = nw_mob value = 0' in effects.split('nw_mobilization = {')[1].split('else =')[0]
    for side in ('attacker','defender'):
        assert f'join_war_as_{side} = {{ war = scope:nw_war' in effects
    assert 'has_truce_with = c:FRA' in all_scripts
    assert 'var:nw_members >= 2' in all_scripts and all_scripts.count('var:nw_tension >= 70')==2
    assert 'var:nw_peace_ticks >= 6' in effects and effects.count('remove_truce_with = ')==2
    assert 'name = nw_muster_wait months = 12' in effects and effects.count('add_manpower = 60')==1
    assert all_scripts.count('nw_imperial_muster = yes')==2
    assert 'tc_revanche = {' in read(common/'casus_belli/tc_revanche.txt')
    assert all_scripts.count('type = casus_belli:tc_revanche')==2
    assert 'scope:target_country = { nw_revanche_target = yes }' in all_scripts
    flag=read(out/'main_menu/common/coat_of_arms/coat_of_arms/tc_french_empire.txt')
    assert 'flag = "tc_french_empire"' in read(out/'main_menu/setup/1805/10_countries.txt').split('\n\t\tFRA = {')[1].split('\n\t\t}')[0]
    for texture in re.findall(r'texture = "(.*?)"',flag):
        assert next((game/'main_menu/gfx').rglob(texture), None),texture
    actions=read(common/'generic_actions/nw_wars.txt')
    assert set(re.findall(r'(?m)^nw_(\w+) = \{',actions))==set(ACTIONS)
    assert sorted(map(int,re.findall(r'add_gold = (-?\d+)',actions.split('nw_subsidy = {')[1])))==[-600,600]
    for icon in re.findall(r'icon = (\w+)',actions):
        assert (game/'main_menu/gfx/interface/icons/generic_actions'/(icon+'.dds')).exists(),icon
    for lang in ('english','russian'):
        labels=read(out/f'main_menu/localization/{lang}/coalition_l_{lang}.yml')
        found=set(re.findall(r'(?m)^ ([\w.]+):',labels))
        required=set(re.findall(r'(?:text|tooltip|name|title|desc) = "?(nw[\w.]+)',all_scripts))
        required={k for k in required if not k.startswith('nw_') or k.startswith(('nw_label_','nw_tip_','nw_settlement','nw_france','nw_enemies'))}
        required.update(('nw_wars','nw_wars_desc','tc_coronation'))
        required.update(('tc_choose_crown','tc_choose_claimant','tc_install_claimant',
                         'tc_install_claimant_desc','tc_install_claimant_PROV','war_goal_tc_take_crown',
                         'war_goal_tc_take_crown_desc','tc_crown_nominee','tc_crown_nominee_entry',
                         'tc_crown_nominee_entry_short','tc_crown_nominee_desc'))
        for k in ACTIONS:
            required.update(('nw_'+k,'nw_'+k+'_desc','PERFORM_nw_'+k+'_ACTION_TITLE'))
        required.update('STATIC_MODIFIER_NAME_'+k for k in defined)
        assert not required-found,(lang,required-found)
    print('Napoleonic Wars:',len(defined),'modifiers,',len(ACTIONS),'actions, RU/EN and cleanup verified.')
