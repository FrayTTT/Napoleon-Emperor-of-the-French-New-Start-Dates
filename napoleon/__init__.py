"""Generate a separate set of EU5 situation scripts for the 1805 bookmark."""
from pathlib import Path
from .actions import ACTIONS, generate_actions

BASE = Path(__file__).parent
# Threshold, monthly manpower, extra reserve in game units (flat), morale, discipline.
AUTH = [(90,1,75,.20,.05),(80,.8,60,.15,.04),(70,.6,45,.10,.03),
        (60,.4,30,.075,.02),(50,.2,15,.05,.01),(40,0,0,0,0),
        (30,-.1,-10,-.05,0),(20,-.2,-20,-.10,-.02),(10,-.35,-30,-.15,-.03),(0,-.5,-40,-.2,-.05)]
MOB = [(4,2,-.30,-.20),(3,1,-.15,-.10),(2,.5,-.07,-.05),(1,.25,-.03,-.02),(0,0,0,.02)]
FATIGUE = [(81,-.6,-.15,-.15),(61,-.4,-.08,-.08),(41,-.25,0,-.05),(21,-.1,0,0)]
PRESSURE = [(3,.50),(2,.35),(1.5,.20),(1.25,.10)]
MAN='global_manpower_modifier'
PROD='global_production_efficiency'
SAT='global_estate_target_satisfaction'
GROUPS={
    'authority': (AUTH,(MAN,'max_manpower','land_morale_modifier','discipline')),
    'mob': (MOB,(MAN,PROD,SAT)),
    'fatigue': (FATIGUE,(MAN,PROD,SAT)),
    'ratio': (PRESSURE,(MAN,)),
}
def key(group,n):
    return f'nw_{group}_{n}'.replace('.','_')

def remove(k):
    return f'if = {{ limit = {{ has_country_modifier = {k} }} remove_country_modifier = {k} }}'

def generate(put,label):
    def source(name):
        return (BASE/name).read_text(encoding='utf-8-sig')
    for folder,name in [('casus_belli','tc_install_claimant'),('peace_treaties','tc_crown_nominee'),
                        ('wargoals','tc_take_crown'),('biases','tc_coronation')]:
        put(f'in_game/common/{folder}/{name}.txt','\ufeff'+source(name+'.txt'))
    for line in source('text.tsv').splitlines():
        if line.strip():
            label(*line.split('|'))
    put('main_menu/common/coat_of_arms/coat_of_arms/tc_french_empire.txt','''\ufefftc_french_empire = {
    pattern = "pattern_solid.dds"
    color1 = "white"
    colored_emblem = {
        texture = "ce_tricolor_vertical.dds"
        color1 = hsv360 { 218 88 38 }
        color2 = "white"
        color3 = hsv360 { 355 86 73 }
    }
    colored_emblem = {
        texture = "ce_eagle_crowned_shield.dds"
        color1 = hsv360 { 42 94 82 }
        color2 = hsv360 { 31 98 43 }
        color3 = "yellow_mid"
        instance = { position = { 0.5 0.47 } scale = { 0.33 0.46 } }
    }
}
''')
    modifiers=[]
    def mod(k,ru,en,values):
        label(k,ru,en)
        label('STATIC_MODIFIER_NAME_'+k,ru,en)
        body='\n'.join(f'    {name} = {v}' for name,v in values if v)
        modifiers.append(f'{k} = {{\n    game_data = {{ category = country }}\n{body}\n}}')
    mod('nw_member','Антифранцузская коалиция','Anti-French coalition',[])
    mod('nw_callup','Императорский набор','Imperial levy',[('max_manpower',60)])
    put('in_game/common/casus_belli/tc_revanche.txt','''\ufefftc_revanche = {
    years = 2
    create_visible = { always = no }
    create_enabled = { always = no }
    declare_enabled = {
        nw_active = yes
        OR = {
            AND = { nw_emperor = yes scope:target = { nw_eligible = yes } }
            AND = { nw_eligible = yes scope:target = { tag = FRA } }
        }
    }
    war_goal_type = take_capital_imperial
    ai_will_do = { add = { desc = "BASE" value = 60 } }
}
''')
    mod('nw_legacy','Наследие революции','Legacy of the Revolution',[(MAN,.15)])
    mod('nw_sailors','Морской набор','Naval recruitment',[('global_sailors_modifier',.40)])
    refresh=[]
    clear=[]
    for name in ['authority','tension','ambition','unity','fatigue']:
        refresh.append(f'set_variable = {{ name = nw_{name} value = {{ value = var:nw_{name} min = 0 max = 100 }} }}')
    refresh.append('if = { limit = { nw_emperor = no } set_variable = { name = nw_authority value = 0 } }')
    for group,(rows,fields) in GROUPS.items():
        names=[key(group,r[0]) for r in rows if any(r[1:])]
        clear.extend(names)
        cases=[]
        for n,*stats in rows:
            k=key(group,n)
            gate={'authority':'nw_emperor = yes','ratio':'var:nw_fighting > 0'}.get(group,'')
            cleanup='\n'.join(map(remove,names))
            body=cleanup
            if any(stats):
                ru,en={
                    'authority':(f'Авторитет Наполеона · {n}+',f'Authority of Napoleon · {n}+'),
                    'mob':(['Мирное положение','Ограниченный призыв','Всеобщий призыв','Массовая мобилизация','Отечество в опасности'][int(n)] if group=='mob' else '',
                           ['Peacetime','Limited conscription','General conscription','Mass mobilization','Fatherland in danger'][int(n)] if group=='mob' else ''),
                    'fatigue':(f'Усталость от призыва · {n}+',f'Conscription fatigue · {n}+'),
                    'ratio':(f'Превосходство коалиции · ×{n}',f'Coalition advantage · ×{n}'),
                }[group]
                mod(k,ru,en,zip(fields,stats,strict=True))
                body=f'''if = {{
                    limit = {{ NOT = {{ has_country_modifier = {k} }} }}
                    {cleanup}
                    add_country_modifier = {{ modifier = {k} years = -1 mode = add_and_extend }}
                }}'''
            cases.append(f'if = {{ limit = {{ {gate} var:nw_{group} >= {n} }}\n{body}\n}}')
        refresh.append('\nelse_'.join(cases)+'\nelse = {\n'+cleanup+'\n}')
    refresh.append('''if = {
        limit = { monthly_sailors < 0 NOT = { has_country_modifier = nw_sailors } }
        add_country_modifier = { modifier = nw_sailors months = 6 mode = add_and_extend }
    }''')
    put('main_menu/common/static_modifiers/nw.txt','\n'.join(modifiers)+'\n')
    fx=source('effects.txt')+'\nnw_refresh = {\n'+'\n'.join(refresh)+'\n}\n'
    fx+='nw_clear = {\n'+'\n'.join(map(remove,['nw_legacy','nw_sailors','nw_callup',*clear]))+'\n}\n'
    for side,opposite in [('attacker','defender'),('defender','attacker')]:
        fx+=f'''nw_join_{side} = {{
            every_country = {{
                limit = {{
                    has_country_modifier = nw_member nw_eligible = yes
                    NOT = {{ is_at_war_with = c:FRA }}
                    NOT = {{ is_at_war_with = scope:nw_leader }}
                    NOT = {{ has_truce_with = c:FRA }}
                    NOT = {{ is_fighting_war_together_with = c:FRA }}
                    NOT = {{ scope:nw_war = {{ is_in_war = prev }} }}
                }}
                save_scope_as = nw_invitee
                if = {{
                    limit = {{
                        NOT = {{ scope:nw_war = {{ any_{opposite} = {{
                            OR = {{
                                is_allied_with = {{ target = scope:nw_invitee }}
                                has_truce_with = scope:nw_invitee
                                is_fighting_war_together_with = scope:nw_invitee
                            }}
                        }} }} }}
                    }}
                    join_war_as_{side} = {{ war = scope:nw_war call_in_subjects = yes }}
                }}
            }}
        }}
        '''
    fx+='''nw_call_allies = {
        every_current_war = {
            limit = { OR = {
                AND = { any_attacker = { tag = FRA } defender_leader = { has_country_modifier = nw_member } }
                AND = { any_defender = { tag = FRA } attacker_leader = { has_country_modifier = nw_member } }
            } }
            save_scope_as = nw_war
            if = {
                limit = { any_attacker = { tag = FRA } }
                defender_leader = { save_scope_as = nw_leader }
                nw_join_defender = yes
            }
            else = {
                attacker_leader = { save_scope_as = nw_leader }
                nw_join_attacker = yes
            }
        }
    }
    '''
    fx+='nw_strip_authority = {\nset_variable = { name = nw_authority value = 0 }\n'
    fx+='\n'.join(remove(key('authority',n)) for n,*stats in AUTH if any(stats))+'\n}\n'
    put('in_game/common/scripted_effects/nw.txt',fx)
    put('in_game/common/generic_actions/nw_wars.txt',generate_actions())
    put('in_game/common/generic_action_ai_lists/nw_list.txt',
        'nw_list = { potential = { tag = GBR nw_active = yes } actions = { nw_subsidy } }\n')
    messages=[]
    for action in ACTIONS:
        prefix=f'PERFORM_nw_{action}_ACTION'
        messages.append(f'{prefix} = {{ log = yes onmap = no popup = no idle = no option = yes pausepopup = no message_category = diplomacy }}')
        name=f"[ShowGenericActionName('nw_{action}')]"
        line="[SCOPE.sCountry('actor').GetName] — "+name
        for suffix,value in dict(SETUP=name,HEADER='$MESSENGER$',TITLE=line,LOG=line,
                                 EFFECTS='$EFFECT$',BTN1='OK',BTN2='OK',BTN3='$common_string_go_to$',MAP='').items():
            label(prefix+'_'+suffix,value,value)
    put('main_menu/gui/messagetypes/nw_messages.txt','\n'.join(messages)+'\n')
    for folder in ('scripted_triggers','on_action','situations'):
        put('in_game/common/'+folder+'/nw_wars.txt',source('triggers.txt' if folder=='scripted_triggers' else folder+'.txt'))
    put('in_game/events/nw.txt',source('events.txt'))
    panel=source('panel.gui')
    lines=[]
    for name in ['authority','ambition','tension','unity','fatigue','mob','number','members','fighting','cooldown','ratio']:
        v=f"GetCountry('FRA').MakeScope.GetVariable('nw_{name}').GetValue"
        bar='expand = {}'
        if name in ['authority','ambition','tension','unity','fatigue']:
            bar=f'progressbar = {{ size = {{ 115 10 }} using = morale_progressbar_bar value = "[FixedPointToFloat({v})]" }}'
        digits=2 if name=='ratio' else 0
        lines.append(f'''hbox = {{
            layoutpolicy_horizontal = expanding
            spacing = 6
            text_single = {{ text = "nw_label_{name}" tooltip = "nw_tip_{name}" }}
            expand = {{}}
            {bar}
            text_single = {{ size = {{ 60 26 }} align = center autoresize = no text = "[{v}|{digits}]" }}
        }}''')
    put('in_game/gui/panels/situation/nw_wars.gui',panel.replace('@ROWS@','\n'.join(lines)))
