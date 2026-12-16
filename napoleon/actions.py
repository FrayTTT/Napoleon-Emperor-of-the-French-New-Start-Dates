"""Situation actions. France's AI manages its own conscription on the monthly tick."""
ACTIONS = {
    'mobilize':('''tag = FRA at_war = yes var:nw_mob < 4
        OR = { var:nw_mob < 3 nw_emergency = yes }
        NOT = { has_variable = nw_order }''',
        '''change_variable = { name = nw_mob add = 1 }
        set_variable = { name = nw_order months = 2 }
        nw_refresh = yes''',0),
    'stand_down':('''tag = FRA var:nw_mob > 0 NOT = { has_variable = nw_order }''',
        '''change_variable = { name = nw_mob add = -1 }
        set_variable = { name = nw_order months = 2 }
        nw_refresh = yes''',0),
    'congress':('''tag = FRA at_war = no gold >= 600 var:nw_tension >= 15
        NOT = { has_variable = nw_congress_wait }''',
        '''add_gold = -600
        change_variable = { name = nw_tension add = -15 }
        change_variable = { name = nw_ambition add = -10 }
        change_variable = { name = nw_authority add = -5 }
        set_variable = { name = nw_congress_wait months = 24 }
        nw_refresh = yes''',0),
    'pledge':('nw_can_join = yes',
        '''nw_sign = yes
        c:FRA = { change_variable = { name = nw_unity add = 5 } nw_count = yes }''',0),
    'withdraw':('has_country_modifier = nw_member NOT = { is_at_war_with = c:FRA }',
        'nw_leave = yes c:FRA = { nw_count = yes }',0),
    'subsidy':('''tag = GBR has_country_modifier = nw_member gold >= 1200
        NOT = { has_variable = nw_paid }
        any_country = { has_country_modifier = nw_member NOT = { tag = GBR } is_at_war_with = c:FRA }''',
        '''ordered_country = {
            limit = { has_country_modifier = nw_member NOT = { tag = GBR } is_at_war_with = c:FRA }
            order_by = military_strength
            max = 1
            check_range_bounds = no
            add_gold = 600
            c:GBR = { add_gold = -600 set_variable = { name = nw_paid months = 6 } }
            c:FRA = { change_variable = { name = nw_unity add = 5 } }
        }''',1),
}

def generate_actions():
    text=''
    icons=dict(mobilize='ask_tribes_for_manpower',stand_down='sponsor_troop_feast',
               congress='hyw_sign_truce',pledge='join_religious_league',
               withdraw='leave_international_organization',subsidy='request_aid')
    for k,(condition,body,ai) in ACTIONS.items():
        text+=f'''
nw_{k} = {{
    type = situation
    icon = {icons[k]}
    ai_tick = {"monthly" if ai else "never"}
    ai_tick_frequency = 1
    potential = {{
        scope:actor ?= {{ nw_active = yes {condition} }}
    }}
    select_trigger = {{
        looking_for_a = situation
        target_flag = recipient
        name = "choose_situation"
        column = {{ data = name }}
        visible = {{ situation:nw_wars = this situation_is_active = yes }}
    }}
    effect = {{
        scope:actor ?= {{
            if = {{
                limit = {{ nw_active = yes {condition} }}
                {body}
            }}
        }}
    }}
    ai_will_do = {{ add = {ai} }}
}}
'''
    return text
