"""Resolve additive 1337 templates, retaining their local specialisations."""
import re
from collections import Counter

def modernize(common,cities,build,owner,urban,europe,targets,pop,pops,put):
    def clean(p):
        return re.sub(r'#[^\n]*','',p.read_text(encoding='utf-8-sig'))
    def definitions(folder):
        return {m[1]:m[2] for p in sorted((common/folder).glob('*.txt'))
                for m in re.finditer(r'(?ms)^(\w+)\s*=\s*\{(.*?)^\}',clean(p))}
    templates=definitions('town_setups')
    buildings=definitions('building_types')
    upgrade={old:k for k,t in buildings.items() for old in re.findall(r'\bobsolete\s*=\s*(\w+)',t)}
    def resolve(name,chain=()):
        assert name not in chain
        stock=Counter()
        for kind,n in re.findall(r'(\w+)\s*=\s*(\w+)',templates[name]):
            if kind=='copy_from':stock.update(resolve(n,chain+(name,)))
            else:stock[kind]+=int(n)
        return stock
    def latest(kind):
        while kind in upgrade and kind!='grand_marketplace':
            kind=upgrade[kind]
        return kind
    assert latest('marketplace')=='grand_marketplace'
    eligible={l for l in urban if l in pops and owner.get(l) in targets
              and owner[l] not in ('TUR','QNG','IRA') and (l in europe or owner[l]=='USA')}
    extra=Counter()
    workshops={}
    def standalone(m):
        kind,k,v,l=m.groups()
        if k not in targets or owner.get(l)!=k or l not in europe:return m[0]
        if kind=='charcoal_maker':return m[0].replace(kind,latest(kind),1)
        if kind=='marketplace':return m[0].replace(kind,'grand_marketplace',1)
        if l not in eligible or pop(l)<8:return m[0]
        workshops.setdefault(l,Counter())[latest(kind)]+=int(v)
        return ''
    def explicit(m):
        k,v,l=m.groups()
        if l not in eligible or k!=owner[l]:return m[0]
        extra[l]+=int(v)
        return ''
    build=re.sub(r'marketplace = \{ tag = (\w+) level = (\d+) location = (\w+) \}',explicit,build)
    build=re.sub(r'\b(charcoal_maker|scriptorium|fine_cloth_guild|marketplace) = \{ tag = (\w+) level = (\d+) location = (\w+) \}',standalone,build)
    inherited={}
    versions={}
    def rewrite(m):
        l,rank,original,attributes=m.groups()
        if l not in eligible:return m[0]
        size=pop(l)
        inventory=resolve(original) if original else Counter()
        base=Counter()
        mills=Counter()
        for kind,n in inventory.items():
            dest=latest(kind)
            if dest.endswith(('_mill','_factory')) and size>=8:
                mills[dest]+=n
            elif dest in ('grand_marketplace','winery_manufactory'):
                base[dest]+=n
            else:
                base[kind]+=n
        base['grand_marketplace']=max(1,base['grand_marketplace']+extra[l])
        if size>=60:base['jewelry_guild']+=1
        if size>=100:base['grand_marketplace']+=1
        mills.update(workshops.get(l,{}))
        inherited[l]=mills
        versions[l]=base
        return f'{l} = {{ rank = {rank} town_setup = tc1805_{l}{attributes} }}'
    cities=re.sub(r'(\w+) = \{ rank = (\w+)(?: town_setup = (\w+))?([^{}\n]*) \}',rewrite,cities)
    assert set(versions)==eligible,eligible-set(versions)
    text=[]
    for l,row in sorted(versions.items()):
        text.append('tc1805_'+l+' = {')
        for kind,n in row.items():
            assert kind in buildings and n>=1,(l,kind,n)
            text.append(f'\t{kind} = {n}')
        text.append('}')
    put('in_game/common/town_setups/tc1805.txt','\n'.join(text)+'\n')
    print('Modern town setups:',len(versions),'Paris:',versions['paris'])
    return cities,build,inherited
