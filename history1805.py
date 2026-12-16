"""Build the in-game history and the bilingual reading copy from one source."""
def histories(root,game,read,put,label,owner,europe,targets):
    path='in_game/common/customizable_localization/country_history.txt'
    base=read(game/path)
    entries=[]
    seen=set()
    doc=['# 1 сентября 1805 года · 1 September 1805','',
         'Исторические справки для окна страны. У малых владений название иногда дано по столице или области. Теги в скобках служат для поиска.','']
    for row in read(root/'history.tsv').splitlines():
        if not row:continue
        tag,title,ru,en=row.split('|')
        assert tag not in seen and tag in owner.values() and '"' not in row and ru and en,tag
        seen.add(tag)
        key='tc_history_'+tag
        label(key,ru,en)
        doc.extend([f'## {title} ({tag})','',ru,'',en,''])
        for alias in [tag]+{'UBV':['BAV'],'NAP':['TWS']}.get(tag,[]):
            entries.append(f'\ttext = {{ localization_key = {key} trigger = {{ tag = {alias} OR = {{ has_global_variable = tc_ready has_global_variable = nsd_start_1807 AND = {{ NOT = {{ has_global_variable = nsd_vanilla_start }} current_date >= 1805.9.1 current_year < 1851 }} }} }} }}')
    missing=({owner[l] for l in europe & owner.keys()}|set(targets))-seen
    assert not missing,missing
    assert base.count('type = country')>=1
    put(path,'\ufeff'+base.replace('type = country','type = country\n'+'\n'.join(entries),1))
    doc.extend(['## Источники для контекста','',
        'Хронология кампании сверялась с [Fondation Napoléon](https://www.napoleon.org/en/history-of-the-two-empires/timelines/austerlitz-2-december-1805-a-timeline). Для границ и статуса немецких и итальянских земель использована [карта GHDI за 1803 год](https://germanhistorydocs.org/en/the-holy-roman-empire-1648-1815/germany-and-italy-1803.pdf). Игровые владения местами объединяют несколько юрисдикций.'])
    (root/'History-1805.md').write_text('\n'.join(doc)+'\n',encoding='utf-8')
    print('Historical introductions:',len(seen))
