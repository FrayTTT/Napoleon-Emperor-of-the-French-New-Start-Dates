"""Regional rules for 1805 only. Never change vanilla location or advance definitions."""
from collections import Counter
import re

def prepare(data,geography,inner,urban,pops,owner,src,put,read):
    geography=re.sub(r'#[^\n]*','',geography)
    region={}
    for part in ('europe','america','asia','africa'):
        body=inner(geography,re.search('(?m)^'+part+r' = \{',geography).start())
        for group in re.findall(r'\{([^{}]+)\}',body):
            for loc in group.split():region[loc]=part
    all_inst=re.findall(r'(\w+) = \{ active = yes birth_place = \w+',data['02'])
    assert len(all_inst)==16
    old={l:re.findall(r'(\w+)\s*=\s*yes',t) for l,t in re.findall(r'(?m)^\t(\w+) = \{([^}]*)\}',data['08'])}
    result=[]
    stats=Counter()
    for l in sorted(set(old)|set(pops)|set(owner)):
        area=region.get(l)
        inst=old.get(l,[])
        if area in ('europe','america'):
            inst=all_inst
        elif area=='asia':
            # Keep thin coverage outside cities. No new institutions in
            # previously uncovered rural settlements.
            inst=[k for k in ('legalism','meritocracy','feudalism') if k in inst][:2]
            if l in urban:
                inst=['feudalism','legalism']
                if owner.get(l) in ('QNG','TKG','KOR') or l=='dadu':inst+=['meritocracy']
                inst+=['printing_press','global_trade']
                if owner.get(l)!='QNG':inst+=['banking','professional_armies']
                if l in ('dadu','kyoto','guangzhou','nanjing','hangzhou','hanyang','agra','delhi','isfahan','tabriz','baghdad'):
                    inst+=['manufactories']
        elif area=='africa':
            inst=['feudalism'] if 'feudalism' in inst and l in owner else []
            if l in urban:inst=['feudalism','legalism']
        if area and l in owner:stats[area,len(inst)]+=1
        if inst:result.append('\t'+l+' = { '+' '.join(k+' = yes' for k in inst)+' }')
    print('Institutions in owned locations:',sorted(stats.items()))
    data['08']='locations = {\n'+'\n'.join(result)+'\n}\n'
    # Classify states by capital. Overseas possessions never reset the metropole.
    profiles={}
    for m in re.finditer(r'(?m)^\t\t(\w+) = \{',data['10']):
        t=inner(data['10'],m.start())
        cap=re.search(r'\bcapital = (\w+)',t)
        if cap:profiles[m[1]]=region.get(cap[1])
    assert profiles['QNG']=='asia' and profiles['ETH']=='africa'
    # Some countries inherit their initial research rank via nested setup files.
    cache={}
    def template(m):
        name=m[1]
        if name not in cache:
            path='main_menu/setup/templates/'+name+'.txt'
            original=read(src/path)
            changed=reset(original)
            cache[name]=name
            if original!=changed:
                cache[name]='tc_af_'+name
                put('main_menu/setup/templates/'+cache[name]+'.txt',changed)
        return 'include = "'+cache[name]+'"'
    def reset(t):
        t=re.sub(r'starting_technology_level = \d+','starting_technology_level = 0',t)
        return re.sub(r'include = "(\w+)"',template,t)
    countries=data['10']
    for m in re.finditer(r'(?m)^\t\t(\w+) = \{',data['10']):
        if profiles.get(m[1])=='africa':
            original=inner(data['10'],m.start())
            countries=countries.replace(original,reset(original),1)
    data['10']=countries
    ages={}
    for p in (src/'in_game/common/advances').glob('*.txt'):
        text=re.sub(r'#[^\n]*','',read(p))
        for k,n in re.findall(r'(?ms)^(\w+)\s*=\s*\{(?:(?!^\}).)*?\bage\s*=\s*age_(\d)',text):
            ages[k]=int(n)
    effects=read(src/'in_game/common/scripted_effects/nsd_advances.txt')
    packs={k:re.findall(r'research_advance = advance_type:(\w+)',body) for k,body in
           re.findall(r'(?ms)^nsd_advances_1807_sphere_(\w+) = \{(.*?)^\}',effects)}
    early='agriculture_advance bronze_working iron_working mining_advance city_building_advance organized_religion trade_advance_age_of_trad ranching taxation_advance weapon_guild_advance road_building unlock_archers_advance unlock_footmen_advance unlock_feudal_levy_advance'.split()
    assert all(ages[k]==1 for k in early)
    def pack(key,values):
        return key+' = {\n'+''.join('\tresearch_advance = advance_type:'+k+'\n' for k in values)+'}\n'
    blocks=[pack('tc_africa_basic',early)]
    for sphere,values in packs.items():
        subset=[k for k in values if ages[k]<=4]
        blocks.append(pack('tc_asia_'+sphere,subset))
        if sphere=='east_asia':print('East Asia common advances:',len(values),'->',len(subset))
    put('in_game/common/scripted_effects/tc_regions.txt','\n'.join(blocks))
    def adjust(t):
        counts=Counter()
        def choose(m):
            tag,body,sphere=m.groups()
            area=profiles.get(tag)
            if area is None:
                if sphere in ('west_africa','east_africa'):area='africa'
                elif sphere in ('east_asia','inner_asia','southeast_asia','india','middle_east'):area='asia'
            if area=='africa':
                counts[area]+=1
                return 'c:'+tag+' ?= { tc_africa_basic = yes }'
            if area=='asia':
                counts[area]+=1
                text=m[0].replace('nsd_advances_1807_sphere_'+sphere,'tc_asia_'+sphere)
                text=re.sub(r'research_advance = advance_type:(\w+)',lambda x:x[0] if ages.get(x[1],1)<=4 else '',text)
                return text
            return m[0]
        updated=re.sub(r'c:(\w+) \?= \{([^{}]*?nsd_advances_1807_sphere_(\w+) = yes[^{}]*)\}',choose,t)
        print('Regional grants:',counts)
        assert counts['africa']>0 and counts['asia']>0
        return updated
    return adjust
