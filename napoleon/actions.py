"""Situation actions. France's AI manages its own conscription on the monthly tick."""
ACTIONS = {
    'nominate':('''is_subject = no
        NOT = { has_variable = tc_claim_country }
        NOT = { any_current_war = { casus_belli ?= casus_belli:tc_install_claimant attacker_leader = scope:actor } }''',
        '''set_variable = { name = tc_claim_country value = scope:target_country years = 3 }
        set_variable = { name = tc_claim_person value = scope:target_character years = 3 }
        add_casus_belli = {
            type = casus_belli:tc_install_claimant
            target = scope:target_country
            character = scope:target_character
            years = 3
        }''',0),
    'retract':('has_variable = tc_claim_country',
        '''if = {
            limit = { exists = var:tc_claim_country }
            remove_casus_belli = { type = casus_belli:tc_install_claimant target = var:tc_claim_country }
        }
        tc_clear_nomination = yes''',0),
    'mobilize':('''tag = FRA at_war = yes var:nw_mob < 4
        OR = { var:nw_mob < 3 nw_emergency = yes }
        NOT = { has_variable = nw_order }''',
        '''change_variable = { name = nw_mob add = 1 }
        set_variable = { name = nw_order months = 2 }
        nw_refresh = yes
        nw_imperial_muster = yes''',0),
    'challenge':('nw_revanche_target = yes',
        '''nw_end_armistice = yes
        add_casus_belli = { type = casus_belli:tc_revanche target = c:FRA years = 2 }
        set_variable = { name = nw_revanche_wait months = 12 }
        c:FRA = { change_variable = { name = nw_tension add = 10 } nw_refresh = yes }''',0),
    'ultimatum':('nw_emperor = yes custom_tooltip = { text = nw_tip_ultimatum_target any_country = { nw_revanche_target = yes } }',
        '''scope:target_country = {
            nw_end_armistice = yes
            set_variable = { name = nw_revanche_wait months = 12 }
        }
        add_casus_belli = { type = casus_belli:tc_revanche target = scope:target_country years = 2 }
        change_variable = { name = nw_tension add = 10 }
        change_variable = { name = nw_ambition add = 5 }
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
    icons=dict(nominate='claim_high_kingship',retract='proclaim_decree',
               mobilize='ask_tribes_for_manpower',stand_down='sponsor_troop_feast',
               congress='hyw_sign_truce',pledge='join_religious_league',
               withdraw='leave_international_organization',subsidy='request_aid',
               challenge='join_religious_league',ultimatum='hyw_sign_truce')
    for k,(condition,body,ai) in ACTIONS.items():
        selector=guard=''
        if k=='nominate':
            selector='''select_trigger = {
        looking_for_a = country
        target_flag = target_country
        name = "tc_choose_crown"
        none_available_msg_key = "no_valid_countries"
        column = { data = name }
        visible = {
            tc_open_throne = yes
            NOT = { this = scope:actor }
            NOT = { is_at_war_with = scope:actor }
        }
    }
    select_trigger = {
        looking_for_a = character
        source = actor
        target_flag = target_character
        name = "tc_choose_claimant"
        none_available_msg_key = "no_valid_characters"
        column = { data = character_info }
        visible = { tc_candidate = yes owner = scope:actor }
    }'''
            guard='''exists = scope:target_country exists = scope:target_character
                    scope:target_country = {
                        tc_open_throne = yes
                        NOT = { this = scope:actor }
                        NOT = { is_at_war_with = scope:actor }
                    }
                    scope:target_character = { tc_candidate = yes owner = scope:actor }'''
        if k=='ultimatum':
            selector='''select_trigger = {
        looking_for_a = country
        target_flag = target_country
        name = "choose_country"
        none_available_msg_key = "no_valid_countries"
        column = { data = name }
        visible = { nw_revanche_target = yes }
    }'''
            guard='exists = scope:target_country scope:target_country = { nw_revanche_target = yes }'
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
    {selector}
    effect = {{
        scope:actor ?= {{
            if = {{
                limit = {{ nw_active = yes {condition} {guard} }}
                {body}
            }}
        }}
    }}
    ai_will_do = {{ add = {ai} }}
}}
'''
    return text
