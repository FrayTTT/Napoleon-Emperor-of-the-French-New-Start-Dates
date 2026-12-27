"""Opening manpower, in EU5 units of 1,000 people."""
TIERS = [
    (50, 'tag = FRA'),
    (20, 'OR = { tag = GBR tag = HAB tag = RUS tag = PRU tag = SPA tag = TUR tag = QNG tag = SWE tag = IRA }'),
    (10, 'OR = { tag = UBV tag = HUN tag = ITA tag = NED tag = NAP tag = POR }'),
    (5, 'num_locations >= 20'),
    (2, 'num_locations >= 5'),
    (1, None),
]

def generate_reserves(put,label):
    modifiers=[]
    schedule=[]
    events=['namespace = tcreserves']
    label('tcreserves.title','Napoleon | Emperor of the French • Рекрутский потенциал',
          'Napoleon | Emperor of the French • Manpower reserves')
    label('tcreserves.a','Принять отчёт','Record the muster')
    for amount,condition in TIERS:
        key=f'tc_muster_{amount}'
        for loc in (key,'STATIC_MODIFIER_NAME_'+key):
            label(loc,'Сбор рекрутов','Opening muster')
        label(key+'_desc',
              f'Военные округа представили списки новобранцев. Пополняем резерв до {amount} 000 человек. После первого месяца пройдёт ещё одна сверка списков. Если людей окажется меньше, недостачу восполнят. На полгода лимит резерва повышен.',
              f'The muster rolls are in. We are bringing the reserve up to {amount},000 men. After the first month a final muster will cover any shortfall. Reserve capacity is increased for six months.')
        modifiers.append(f'''{key} = {{
    game_data = {{ category = country }}
    max_manpower = {amount}
}}''')
        branch='if' if not schedule else 'else_if' if condition else 'else'
        limit=f'limit = {{ {condition} }}' if condition else ''
        # Only tc_start schedules a muster. The later manpower refill never pays gold.
        treasury='\n        add_gold = 30000' if amount >= 20 else ''
        schedule.append(f'''    {branch} = {{
        {limit}{treasury}
        set_variable = {{ name = tc_reserve_target value = {amount} }}
        add_country_modifier = {{ modifier = {key} months = 6 mode = add_and_extend }}
        trigger_event_non_silently = {{ id = tcreserves.{amount} days = 2 }}
    }}''')
        events.append(f'''tcreserves.{amount} = {{
    type = country_event
    title = tcreserves.title
    desc = {key}_desc
    outcome = neutral
    illustration_tags = {{ 10 = regular 10 = exterior }}
    trigger = {{ has_global_variable = tc_ready var:tc_reserve_target = {amount} NOT = {{ has_variable = tc_muster_done }} }}
    immediate = {{
        set_variable = tc_muster_done
        tc_fill_reserve = yes
    }}
    option = {{ name = tcreserves.a ai_chance = {{ base = 100 }} }}
}}''')
    events.append('''tcreserves.100 = {
    type = country_event
    hidden = yes
    title = empty_text
    desc = empty_text
    outcome = neutral
    trigger = { has_global_variable = tc_ready has_variable = tc_reserve_target }
    immediate = {
        tc_fill_reserve = yes
        remove_variable = tc_reserve_target
        remove_variable = tc_muster_done
    }
}''')
    effects='tc_schedule_reserve = {\n'+'\n'.join(schedule)+'''
    trigger_event_silently = { id = tcreserves.100 days = 31 }
}
tc_fill_reserve = {
    add_manpower = {
        value = var:tc_reserve_target
        subtract = { value = max_manpower multiply = manpower_percentage }
        min = 0
    }
}'''
    put('main_menu/common/static_modifiers/tc_reserves.txt','\ufeff'+'\n'.join(modifiers)+'\n')
    put('in_game/common/scripted_effects/tc_reserves.txt','\ufeff'+effects+'\n')
    put('in_game/events/tc_reserves.txt','\ufeff'+'\n'.join(events)+'\n')
