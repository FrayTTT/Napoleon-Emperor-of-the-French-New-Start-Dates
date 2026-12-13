"""Regional rules for 1805 only. Never change vanilla location or advance definitions."""
from collections import Counter
import re

def prepare(data,geography,inner,urban,pops,owner,src,put,read,game):
    geography=re.sub(r'#[^\n]*','',geography)
    region={}
    for part in ('europe','america','asia','africa'):
        body=inner(geography,re.search('(?m)^'+part+r' = \{',geography).start())
        for group in re.findall(r'\{([^{}]+)\}',body):
            for loc in group.split():region[loc]=part
    for sub in ('middle_east','north_africa'):
        body=inner(geography,re.search(r'(?m)^\t'+sub+r' = \{',geography).start())
        for group in re.findall(r'\{([^{}]+)\}',body):
            for loc in group.split():
                if loc in region:region[loc]=sub
    # Read the institution list from the game, not from the incomplete NSD
    # activation list. Preserve original birthplaces when present.
    by_age={}
    for p in (game/'in_game/common/institution').glob('age_*_institutions.txt'):
        age=int(p.name.split('_')[1])
        text=read(p)
        by_age[age]=re.findall(r'(?m)^(\w+)\s*=\s*\{',text)
        for name in by_age[age]:
            if re.search(r'\b'+name+r' = \{ active = yes',data['02']):continue
            definition=inner(text,re.search(r'(?m)^'+name+r'\s*=',text).start())
            birth=re.search(r'(?m)^\s*location\s*=\s*(\w+)',definition)[1]
            data['02']=data['02'].replace('institutions = {','institutions = {\n\t\t'+name+' = { active = yes birth_place = '+birth+' }',1)
    all_inst=[k for n in range(1,7) for k in by_age[n]]
    assert len(set(all_inst))==18 and all(len(row)==3 for row in by_age.values())
    old={l:re.findall(r'(\w+)\s*=\s*yes',t) for l,t in re.findall(r'(?m)^\t(\w+) = \{([^}]*)\}',data['08'])}
    result=[]
    stats=Counter()
    for l in sorted(set(old)|set(pops)|set(owner)):
        area=region.get(l)
        inst=old.get(l,[])
        if area in ('europe','america','middle_east','north_africa') or owner.get(l)=='TUR':
            inst=all_inst
        elif area=='asia':
            inst=all_inst[:12]
        elif area=='africa':
            inst=all_inst[:9]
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
    assert profiles['MOR']=='north_africa' and profiles['IRA']=='middle_east'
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
    # Grant the root advances for embraced institutions without automatically
    # researching every dependent advance in the first three ages.
    early.extend(k+'_advance' for k in all_inst[:9])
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
            if tag=='TUR' or area in ('north_africa','middle_east'):
                return m[0].replace('sphere_'+sphere+' = yes','sphere_middle_east = yes')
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
