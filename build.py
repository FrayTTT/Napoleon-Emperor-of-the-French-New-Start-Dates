"""Build the standalone local 1.4 mod from an installed NSD 1.2.0."""
from pathlib import Path
import json,re,sys,shutil,collections
root=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else Path('D:/SteamLibrary/steamapps/workshop/content/3450310/3843467468')
out=root/'build'/'Coalition1805'
def read(p): return p.read_text(encoding='utf-8-sig')
def put(p,t):
    p=out/p
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(t,encoding='utf-8-sig' if p.suffix=='.yml' or p.stem.startswith('nw') else 'utf-8',newline='\n')
meta=json.loads(read(src/'.metadata/metadata.json'))
assert meta['id']=='eu5_new_start_dates' and meta['version']=='1.2.0'
if out.exists():
    assert not out.is_symlink() and json.loads(read(out/'.metadata/metadata.json'))['id']=='coalition1805'
    shutil.rmtree(out)
put('.metadata/metadata.json',json.dumps(dict(name='Napoleon | Emperor of the French [New Start Dates]',id='coalition1805',version='0.7.3',supported_game_version='1.4.*',short_description='The Napoleonic Wars. Lead France or build a coalition, September 1805 to 1850.',tags=['Historical'],relationships=[],game_custom_data={'multiplayer_synchronized':True}),indent=2))
shutil.copyfile(root/'media/cover.png',out/'.metadata/thumbnail.png')
date='1805.9.1'
folder='main_menu/setup/1805/'
old=src/'main_menu/setup/1807'
data={p.name[:2]:read(p) for p in old.glob('*.txt') if p.name!='04_religious_orders.txt'}
def inner(t,start):
    i=t.index('{',start)
    n=1
    for m in re.compile('[{}]').finditer(t,i+1):
        n+=1 if m[0]=='{' else -1
        if not n:return t[start:m.end()]
    raise ValueError(t[start:start+80])
def add(t,x):return t[:t.rindex('}')]+'\n'+x+'\n}'
def records(t,indent):
    return {m[1]:inner(t,m.start()) for m in re.finditer(r'(?m)^'+'\t'*indent+r'(\w+) = \{',t)}
countries=records(data['10'],2)
chars=records(data['05'],1)
owner={}
pattern=r'(own_control_\w+) = \{([^}]*)\}'
for k,t in countries.items():
    for _,ls in re.findall(pattern,t):
        for l in ls.split():owner[l]=k
original=owner.copy()
def move(a,b,ls=None):
    if ls is None:ls=[l for l,k in owner.items() if k==a]
    for l in ls:
        assert owner[l]==a,l
        owner[l]=b
def transfer(a,b,ls):move(a,b,ls.split())
move('POL','PRU')
move('DNZ','PRU')
transfer('WES','HES','kassel eschwege rotenburg frankenberg marburg melsungen hersfeld ziegenhain hofgeismar')
transfer('WES','BRU','brunswick wolfenbuttel helmstedt holzminden blankenburg gandersheim')
transfer('WES','HAN','gottingen einbeck duderstadt alfeld herzberg osnabruck bersenbruck')
move('WES','PRU')
transfer('UBV','HAB','steinfeld winklern lienz bolzano brixen bruneck cavalese merano silandro sterzing villandro trento cles riva rovereto schwaz innsbruck zell_am_ziller kufstein kitzbuhel imst reutte landeck feldkirch bregenz bludenz gunzburg')
transfer('UBV','PRU','ansbach schwabach uffenheim')
transfer('BDE','HAB','konstanz villingen waldshut freiburg mullheim')
transfer('ITA','HAB','pola buzet rovinj krk pag knin novigrad sibenik sinj zadar brac makarska metkovic split kotor belluno pieve feltre aquileia cividale gemona tolmezzo pordenone spilimbergo udine padova este monselice venice mestre treviso castelfranco ceneda chioggia conegliano verona legnago vicenza bassano schio rovigo')
transfer('ITA','PAP','ancona camerino fabriano fermo macerata ascolipiceno')
transfer('ITA','SWI','lugano locarno bellinzona')
transfer('BRG','PRU','kleve wesel essen')
move('BRG','UBV')
move('SIC','NAP')
for l in 'kythira corfu cephalonia leukas zakynthos parga'.split():
    if owner.get(l)=='FRA':owner[l]='RUS'
gone={'WES','DNZ','POL','BRG','SIC'}
def replace_ruler(k,x):
    countries[k]=re.sub(r'\bruler = \w+',f'ruler = {x}',countries[k],count=1)
for k,x in dict(TUR='tur_selim_1789',NAP='nap_ferrante_1759',NED='tc_schimmelpenninck',UBV='tc_max').items():replace_ruler(k,x)
countries['FRA']=countries['FRA'].replace('rank_kingdom','rank_empire').replace('french_feudal_nobility ancient_french_taxation','')
countries['FRA']=add(countries['FRA'],'\t\t\tflag = "tc_french_empire"\n\t\t')
countries['HAB']=countries['HAB'].replace('rank_kingdom','rank_empire')
for k in 'FRA GBR PRU HAB RUS NED ITA'.split():
    countries[k]=re.sub(r'\b(noble_leaders_only|noble_private_armies_privilege|primacy_of_nobility|noble_armies|auxilium_et_consilium)\b','',countries[k])
primary=dict(FRA='french',RUS='muscovite',HAB='danube_bavarian',HUN='hungarian',PRU='prussian',GBR='english',SPA='castilian',TUR='turkish_culture',SWE='swedish',DAN='danish',UBV='danube_bavarian',WUR='swabian',SAX='saxon',BDE='rhine_franconian',ITA='lombard',NED='low_franconian',NAP='neapolitan',POR='portuguese',USA='english',IRA='farsi_culture',QNG='jurchen_culture')
for k,extra in dict(PRU='german_silesian brandenburgish eastern_pomeranian markish',RUS='novgorodian smolenskian_culture ryazanian severian',HAB='czech moravian',FRA='norman',UBV='east_franconian southern_bavarian').items():
    t=countries[k]
    if 'accepted_cultures = {' in t:t=t.replace('accepted_cultures = {','accepted_cultures = { '+extra)
    else:t=add(t,'\t\t\taccepted_cultures = { '+extra+' }\n\t\t')
    countries[k]=t
arrivals=collections.defaultdict(list)
for l,b in owner.items():
    if original[l]!=b:arrivals[b].append(l)
for k,t in list(countries.items()):
    def keep(m):
        ls=[l for l in m[2].split() if owner[l]==k]
        if m[1]=='own_control_core':ls.extend(arrivals[k])
        return m[1]+' = { '+' '.join(ls)+' }' if ls else ''
    x=re.sub(pattern,keep,t)
    if 'own_control_core =' not in t and k in arrivals:
        ls=[l for l,b in owner.items() if b==k and original[l]!=k]
        if ls:x=add(x,'\t\t\town_control_core = { '+' '.join(ls)+' }\n\t\t')
    x=re.sub(r'our_cores_conquered_by_others = \{([^}]*)\}',lambda m:'our_cores_conquered_by_others = { '+' '.join(l for l in m[1].split() if owner.get(l)!=k)+' }',x)
    countries[k]=x
data['10']=data['10'].split('\n\t\t',1)[0]+'\n'+'\n'.join(countries.values())+'\n\t}\n}\n'
dip='\n'.join(l for l in data['12'].splitlines() if not re.search(r'\b(WES|POL|DNZ|BRG|SIC)\b|first = FRA second = (RUS|NAP|SAX|HES|WBG|WUR|BDE|RAG)',l))
data['12']=add(dip,'\n'.join('\tscripted_mutual = { first = %s second = %s type = alliance }'%tuple(x.split()) for x in ['GBR RUS','GBR HAB','HAB RUS','RUS SWE','FRA ITA']))
data['16']=add('war_manager = {}','\n'.join(inner(data['16'],m.start()) for m in re.finditer(r'(?m)^\twar = \{',data['16']) if 'start_date = 1803.' in inner(data['16'],m.start()) or 'start_date = 1804.' in inner(data['16'],m.start())))
hre=read(next((old.parent/'1792').glob('15_*')))
hre=inner(hre,hre.rindex('add_international_organization = {',0,hre.index('type = hre')))
members='HAB PRU HAN UBV BRU WUR HES SAX BDE WBG MAI HAM BRM LUB MKL ANH NSA THU'.split()
members=[k for k in members if k in owner.values()]
hre=re.sub(r'members = \{[^}]*\}','members = { '+' '.join(members)+' }',hre)
hre=hre[:hre.index('emperor =')]+'emperor = { HAB }\n\t\telector = { PRU SAX UBV HAN WUR BDE }\n\t\tarchbishop_elector = { MAI }\n\t\tfree_city = { HAM BRM LUB }\n\t\timperial_prince = { HAB HES BRU WBG }\n\t\t'+hre[hre.index('laws ='):hre.index('ruler_term =')]+'variables = { imperial_authority = 5 }\n\t}'
data['15']=add(data['15'],'\t'+hre)

loc={'russian':{},'english':{}}
def label(key,ru,en):
    for lang,val in zip(loc,[ru,en]):loc[lang][key]=val
def change(id,key,val):
    t=chars[id]
    if re.search(r'\b'+key+r' = \S+',t):
        t=re.sub(r'\b'+key+r' = \S+',key+' = '+val if val else '',t)
    elif val:t=add(t,'\t\t'+key+' = '+val+'\n\t')
    chars[id]=t
for name,b in dict(rus_aleksandr_1801='1777.12.23',pru_friedrich_wilhelm_1797='1770.8.3',spa_carlos_1788='1748.11.11',usa_thomas_jefferson_1801='1743.4.13',nap_giuseppe_1806='1768.1.7',ned_lodewijk_1806='1778.9.2',wes_jerome_1807='1784.11.15').items():change(name,'birth_date',b)
for name in ['tur_selim_1789','nap_ferrante_1759']:change(name,'death_date','')
for name in ['nap_giuseppe_1806','ned_lodewijk_1806','wes_jerome_1807','brg_joachim_1806']:change(name,'tag','FRA')
mur='brg_joachim_1806'
for key,val in dict(culture='french',mil='92',general_trait='born_to_the_saddle').items():change(mur,key,val)
chars[mur]=chars[mur].replace('name_joachim','tc_murat')
label('tc_murat','Иоахим Мюрат','Joachim Murat')
def field(t,key):return re.search(r'\b'+key+r' = (\w+)',t)[1]
def capital(k):return field(countries[k],'capital')
def king(k):return field(countries[k],'ruler')
roles=collections.Counter()
for l in (read(root/'people.txt')+'\n'+read(root/'people_extra.txt')).splitlines():
    if not l or l.startswith('#'):continue
    if '|' not in l:
        k,r,*origin=l.split()
        assert k in owner.values() and len(origin) in (0,2),l
        continue
    id,b,v,names=l.split(' ',3)
    id='tc_'+id
    assert id not in chars and tuple(map(int,b.split('.')))<(1805,9,1)
    label(id,*names.split('|'))
    roles[r]+=1
    if origin:
        culture,religion=origin
    else:
        ref=chars[dict(NED='ned_lodewijk_1806',UBV='pal_karl_1742').get(k,king(k))]
        culture=dict(SWE='swedish',POR='portuguese',NED='low_franconian',ITA='lombard',DAN='danish',UBV='danube_bavarian').get(k,field(ref,'culture'))
        religion=dict(NED='calvinist').get(k,field(ref,'religion'))
    skill=dict(G='mil',A='mil',M='adm',R='adm').get(r,'dip')
    abilities={'adm':54,'dip':58,'mil':45}
    abilities[skill]=v
    if id in ['tc_talleyrand','tc_metternich','tc_czartoryski','tc_castlereagh']:abilities['dip']=v
    entries=dict(culture=culture,religion=religion,estate='nobles_estate',**abilities,birth_date=b,birth=capital(k),tag=k)
    if r=='F':entries['female']='yes'
    if r=='C':entries['estate']='burghers_estate'
    if r=='G':entries['general_trait']=['defensive_planner','goal_oriented','inspirational_leader_general','master_of_arms'][roles[r]%4]
    if r=='A':entries['admiral_trait']=['ironside','ruthless_blockader','naval_showman'][roles[r]%3]
    if r=='M':entries['cabinet_trait']='influential'
    chars[id]='\t'+id+' = {\n\t\tfirst_name = { name = '+id+' }\n'+''.join('\t\t%s = %s\n'%e for e in entries.items())+'\t}'
def key(x):return x if x in chars else 'tc_'+x
def family(dad,mom,kids='',dyn=None):
    if dad and mom:change(key(mom),'spouse',key(dad))
    for child in kids.split():
        if dad:change(key(child),'father',key(dad))
        if mom:change(key(child),'mother',key(mom))
        if dyn:change(key(child),'dynasty',dyn+'_dynasty')
family(king('FRA'),'josephine')
family(None,'josephine','hortense eugene')
family('carlo','letizia','fra_napoleon_1799 nap_giuseppe_1806 ned_lodewijk_1806 wes_jerome_1807 caroline pauline elisa','bonaparte')
family('felice','elisa')
family(king('IRA'),None,'abbasmirza dowlatshah')
family(king('BRU'),None,'blackduke')
family(king('ANH'),None,'anhheir')
family(king('MKL'),None,'mklheir')
family(king('WAL'),None,'ypsilantis')
family('ned_lodewijk_1806','hortense','charles louisjr','bonaparte')
family('nap_giuseppe_1806','julie','zenaide charlotteb','bonaparte')
family(mur,'caroline','achille letiziam lucienm')
family('bernadotte','desiree','oscar')
family(king('RUS'),'elizaveta')
family('paul','maria','rus_aleksandr_1801 konstantin nikolai mikhail anna ekaterina','romanov')
family(king('GBR'),'charlotte','george york william edward ernest augustus adolphus royal augusta elizabeth mary sophia amelia','welfen')
family('george','brunswick','princess','welfen')
family(king('PRU'),'luise','fw wilhelm alexandra carl friederike','hohenzollern')
family(king('HAB'),'theresa','louise leopoldina ferd franzkarl','habsburg')
family(king('SPA'),'parma','fernando carlos francisco carlota','bourbon')
family(king('NAP'),'carolina','francesco theresa','bourbon')
family(king('SWE'),'frederika','gustav sofia amelias')
family(None,king('POR'),'joao')
family('joao','carlota','pedro miguel','braganca')
family('leopold','luisa','hab_franz_1792 karl john','habsburg')
for id,dyn,death in [('paul','romanov','1801.3.23'),('leopold','habsburg','1792.3.1'),('luisa','bourbon','1792.5.15'),('carlo','bonaparte','1785.2.24')]:
    change(key(id),'dynasty',dyn+'_dynasty')
    change(key(id),'death_date',death)
change('tc_paul','mother','rus_yekaterina_1762')
change('rus_yekaterina_1762','birth_date','1729.5.2')
change('rus_yekaterina_1762','death_date','1796.11.17')
change('tc_joao','dynasty','braganca_dynasty')
change(king('POR'),'dynasty','braganca_dynasty')
change('tc_royal','tag','WUR')
change('tc_royal','spouse',king('WUR'))
for id,dyn in dict(max='wittelsbach',karl='habsburg',john='habsburg',ferdinand='habsburg',mahmud='ottomans').items():change(key(id),'dynasty',dyn+'_dynasty')
for k in gone:
    prev=countries[k]
    replace_ruler(k,'random')
    data['10']=data['10'].replace(prev,countries[k])
chars.pop('sic_ferrante_1806',None)
data['05']='character_db = {\n'+'\n'.join(chars.values())+'\n}'

armies=[];fleet=[];ports=set();targets={};leaders=set()
strength=collections.Counter();naval=collections.Counter()
for l in read(root/'forces.txt').splitlines():
    if not l or l.startswith('#'):continue
    a,b,*units=l.split()
    if a!='@':targets[a]=int(b)
    for u in units:
        town,i,c,h,*who=u.split(':')
        i,c,h=map(int,(i,c,h))
        if a=='@':
            assert owner[town]==b,town
            ports.add(town)
            naval[b]+=i+c+h
            ships=''.join(('\t\t\tcreate_sub_unit_of_category = sub_unit_category:navy_'+t+'\n')*n for t,n in [('heavy_ship',i),('light_ship',c),('transport',h)])
            fleet.append('\t\tlocation:'+town+' = {\n\t\t\tif = { limit = { is_port = yes owner = c:'+b+' }\n'+ships+'\t\t\t}\n\t\t}')
            continue
        assert owner[town]==a or town=='utrecht',town
        cmd=''
        if who:
            x=key(who[0])
            assert x not in leaders and field(chars[x],'tag')==a,x
            cmd='\t\tleader = '+x+'\n'
            leaders.add(x)
        if a in ['QNG','IRA','TUR']:
            types=[('musketeers',i),('gallop_cavalry',c),('royal_mortar',h)]
            strength[a]+=i*2.5+c+h
        else:
            types=[('fusiliers',i-i//4),('sharpshooters',i//4),('light_dragoons',c-c//2),('cuirassiers',c//2),('flying_battery',h)]
            strength[a]+=3*i+1.2*(c+h)
        body=''.join(('\t\t\ta_'+t+' = { strength = 1 }\n')*n for t,n in types)
        armies.append('\tarmy = {\n\t\tcountry = '+a+'\n\t\tlocation = '+town+'\n\t\tsub_units = {\n'+body+'\t\t}\n\t\tmorale = 0.9\n'+cmd+'\t}')
data['27']='unit_manager = {\n'+'\n'.join(armies)+'\n}'
pops=records(data['06'],1)
def pop(l):return sum(float(v) for v in re.findall(r'size = ([\d.]+)',pops[l]))
def grow(l,n):
    if n<=0:return
    t=pops[l]
    m=max(re.finditer(r'define_pop = \{ type = (\w+) size = ([\d.]+) culture = (\w+) religion = (\w+)',t),key=lambda x:float(x[2]))
    pops[l]=add(t,'\t\tdefine_pop = { type = peasants size = %.3f culture = %s religion = %s }\n\t'%(n,m[3],m[4]))
by=collections.defaultdict(list)
for l,k in owner.items():
    if l in pops:by[k].append(l)
for k,n in dict(RUS=37500,PRU=9600,HAB=14700,HUN=8600,SWE=3050,IRA=4800).items():
    ratio=n/sum(map(pop,by[k]))
    if ratio>1:
        for l in by[k]:pops[l]=re.sub(r'size = ([\d.]+)',lambda m:'size = %.3f'%(float(m[1])*ratio),pops[l])
for l in ports:grow(l,16-pop(l))
cities,build=data['07'].split('building_manager = ')
urban=set(re.findall(r'(\w+) = \{ rank = ',cities))
maps=(Path(sys.argv[2]) if len(sys.argv)>2 else src.resolve().parents[3]/'common/Europa Universalis V/game')/'in_game/map_data'
geography=read(maps/'definitions.txt')
europe=set(re.findall(r'\b\w+\b',inner(geography,geography.index('europe = {'))))
resource=dict(re.findall(r'(?m)^(\w+) = \{[^}\n]*?raw_material = (\w+)',read(maps/'location_templates.txt')))
assert {'london','paris','vienna'}<=europe and 'patna' not in europe and len(resource)>10000
centres=set('manchester liverpool birmingham sheffield leeds glasgow nottingham belfast newcastle cardiff bristol portsmouth plymouth lille rouen nantes saint_etienne mulhouse strasbourg lyon toulon liege ghent antwerp brussels neva tver kaluga ivanovo yaroslavl kazan ryazan perm ekaterinburg kyiv tula_moscow pskov kharkiv potsdam essen dortmund chemnitz leipzig brno graz linz prague trieste buda pest'.split())
centres={l for l in centres if l in europe and owner.get(l) in targets and l in pops and pop(l)>=8}
for l in sorted((ports|centres)-urban):
    cities=add(cities,'\t'+l+' = { rank = town }')
urban.update(ports|centres)
from towns import modernize
cities,build,inherited=modernize(maps.parent/'common',cities,build,owner,urban,europe,targets,pop,pops,put)
levels={};jobs=collections.Counter();new=[]
for k,n in targets.items():
    allowed={primary[k]}
    for ls in re.findall(r'\baccepted_cultures = \{([^}]*)\}',countries[k]):allowed.update(ls.split())
    def eligible(l):
        scores=collections.Counter()
        for v,cul in re.findall(r'size = ([\d.]+) culture = (\w+)',pops[l]):scores[cul]+=float(v)
        return bool(scores) and scores.most_common(1)[0][0] in allowed
    ls=sorted([l for l in by[k] if eligible(l)],key=lambda l:(l in urban,pop(l)),reverse=True)
    for l in ls:
        if n<=0:break
        if pop(l)<6:continue
        count=min(n,1+int(pop(l)*.025),8)
        levels[l]=count
        jobs[l]+=count
        n-=count
        kind='conscription_center'
        if k=='QNG':kind='barracks' if l in urban else 'training_fields'
        new.append((kind,k,count,l))
for l in sorted(ports):
    new.append(('grand_shipyard',owner[l],1,l))
    jobs[l]+=4
for l,n in jobs.items():
    t=pops[l]
    def convert(m):
        global n
        take=min(n,max(0,float(m[1])-.01))
        if take<=0:return m[0]
        n-=take
        return 'define_pop = { type = peasants size = %.3f %s }\n\t\tdefine_pop = { type = soldiers size = %.3f %s }'%(float(m[1])-take,m[2],take,m[2])
    pops[l]=re.sub(r'define_pop = \{ type = peasants size = ([\d.]+) (culture = \w+ religion = \w+) \}',convert,t)
    if n>.001:
        t=pops[l]
        pops[l]=add(t,'\t\tdefine_pop = { type = soldiers size = %.3f culture = %s religion = %s }\n\t'%(n,field(t,'culture'),field(t,'religion')))
# Distribute secondary industry over existing towns. One mill level employs
# 250 people. Convert peasants locally without adding population.
industry=collections.Counter()
peasants=re.compile(r'define_pop = \{ type = peasants size = ([\d.]+) (culture = \w+ religion = \w+) \}')
goods=['textile_mill','iron_mill','paper_mill','steel_mill','tannery_mill','furniture_mill','glass_mill']
supplies=['firearms_factory','cannons_factory','putrefaction_mill','textile_mill','iron_mill']
speciality={'coal':'steel_mill','iron':'iron_mill','fiber_crops':'paper_mill','livestock':'tannery_mill','wool':'textile_mill','cotton':'textile_mill','lumber':'furniture_mill','sand':'glass_mill'}
for k in targets:
    if k in ('TUR','IRA','QNG'):continue
    towns=sorted((l for l in by[k] if l in urban and pop(l)>=8 and (k=='USA' or l in europe)),key=lambda l:(-pop(l),l))
    for j,l in enumerate(towns):
        size=pop(l)
        # More advanced industrial centres in Britain and the Low Countries.
        rate=0.105 if k in ('GBR','NED') else 0.075 if k in ('FRA','PRU','ITA') else 0.05
        available=sum(max(0,round(float(m[1])*1000)-10) for m in peasants.finditer(pops[l]))
        units=min(48,max(1,int(rate*size)),available//250)
        if not units:continue
        kinds=[goods[j%len(goods)],supplies[j%len(supplies)],goods[(j+3)%len(goods)]]
        kinds[0]=speciality.get(resource.get(l),kinds[0])
        if l in ports:kinds[0]='naval_supplies_mill'
        if l in ('manchester','leeds','lille','rouen','lyon','ghent'):kinds[0]='textile_mill'
        if l in ('birmingham','sheffield','liege','saint_etienne'):kinds[0]='iron_mill'
        if units>12:kinds.extend(['textile_mill','iron_mill','steel_mill','paper_mill','furniture_mill'])
        kinds=list(dict.fromkeys(kinds))
        counts=collections.Counter(kinds[i%len(kinds)] for i in range(units))
        # Merge overlapping industries once. Limit extra jobs to the local pool.
        for kind,n in inherited[l].items():
            counts[kind]+=min(max(0,n-counts[kind]),available//250-sum(counts.values()),max(0,5+int(size*.25)-counts[kind]))
        counts=+counts
        units=sum(counts.values())
        for kind,n in counts.items():
            assert n<=5+int(size*.25)
            new.append((kind,k,n,l))
        industry[k]+=units
        pending=units*250
        def reassign(m):
            global pending
            old_size=round(float(m[1])*1000)
            take=min(pending,max(0,old_size-10))
            if not take:return m[0]
            pending-=take
            return 'define_pop = { type = peasants size = %.3f %s }\n\t\tdefine_pop = { type = laborers size = %.3f %s }'%((old_size-take)/1000,m[2],take/1000,m[2])
        before=pop(l)
        pops[l]=peasants.sub(reassign,pops[l])
        assert pending==0 and abs(pop(l)-before)<1e-6,l
data['06']='locations = {\n'+'\n'.join(pops.values())+'\n}'
def update_building(m):
    kind,k,v,l=m.groups()
    if l in levels and kind in ['sergeantry','armory','training_fields','barracks','regimental_camp','conscription_center']:return ''
    if l in ports and kind in ['dock','dry_dock','shipyard','grand_shipyard']:return ''
    if k==original.get(l) or k in gone:return m[0].replace('tag = '+k,'tag = '+owner.get(l,k))
    return m[0]
build=re.sub(r'(\w+) = \{ tag = (\w+) level = (\d+) location = (\w+) \}',update_building,build)
data['07']=cities+'\nbuilding_manager = '+add(build,'\n'.join('\t%s = { tag = %s level = %d location = %s }'%row for row in new))
for a,b in [('base = -2','base = 2'),('city = 5','city = 10'),('town = 2','town = 5'),('road = 2','road = 3')]:data['14']=data['14'].replace('\t'+a+'\n','\t'+b+'\n')

from institutions import prepare
apply_regions=prepare(data,geography,inner,urban,pops,owner,src,put,read,maps.parents[1])
put('loading_screen/common/defines/zz_tc1805.txt','NGame = {\n    END_DATE = "1850.12.31"\n}\n')
put('main_menu/common/bookmarks/coalition.txt','bookmark_1805 = { start_date = 1805.9.1 end_date = 1850.12.31 setup_folder = "setup/1805" }\n')
sc=read(src/'main_menu/common/scenarios/nsd_scenarios.txt')
sc='\n'.join(inner(sc,m.start()) for m in re.finditer(r'(?m)^(\w+)_1807_scenario = \{',sc)).replace('_1807','_1805')
put('main_menu/common/scenarios/coalition.txt',sc)
label('bookmark_1805_name','Третья коалиция','The Third Coalition')
label('bookmark_1805_desc','1 сентября 1805 года. Великая армия уходит от Ла-Манша к Рейну. Австрия готовит вторжение в Баварию, а русские войска ещё далеко. В Кадисе стоят корабли Вильнёва.','1 September 1805. The Grande Armée leaves the Channel for the Rhine. Austrian troops prepare to enter Bavaria while Russian reinforcements are still far away. Villeneuve lies at Cádiz.')
label('tc_french_finance','Управление прямых налогов','Directorate of Direct Taxes')
label('tc_hab_district','Окружные управления','District offices')
label('tc_gbr_district','Акцизные управления','Excise offices')
label('tc_austrian_finance','Придворная палата','Court Treasury')
label('tc_british_finance','Налог на доходы','Income Tax')
label('tc_qing_finance','Земельные подати Цин','Qing land revenue')
label('tc_logistics','Военное снабжение 1805 года','Military supply 1805')
label('tc_budget','Сокращение военных расходов','Military economies')
label('tc_levy','Дополнительный набор','Additional recruitment')
label('tc_prefecture','Региональное управление','Regional administration')
label('tc_excise','Чрезвычайные акцизы','Emergency excises')
cards=[
('FRA','Проведите корпуса к Дунаю до соединения союзников.','Reach the Danube before the allied armies unite.'),
('GBR','Удержите блокаду и поддержите союзников на континенте.','Maintain the blockade and support your continental allies.'),
('HAB','Прикройте Вену и Северную Италию до подхода русских войск.','Cover Vienna and northern Italy until Russian forces arrive.'),
('RUS','Соединитесь с австрийцами и удержите фронт на Кавказе.','Join the Austrians and hold the Caucasus front.'),
('PRU','Сохраните нейтралитет или решите исход войны на Рейне.','Stay neutral or tip the balance on the Rhine.'),
('SPA','Сохраните связь с колониями под угрозой британской блокады.','Keep colonial routes open under British blockade.'),
('POR','Защитите атлантическую торговлю и границу с Испанией.','Protect Atlantic trade and the Spanish frontier.'),
('SWE','Обезопасьте Померанию и выход в Балтику.','Secure Pomerania and access to the Baltic.'),
('TUR','Селим III пытается укрепить центральную власть.','Selim III seeks to strengthen central authority.'),
('USA','Развивайте земли Луизианы и защищайте нейтральное судоходство.','Develop Louisiana and defend neutral shipping.')]
for k,ru,en in cards:label(k+'_1805_scenario_desc',ru,en)
from reserves import generate_reserves
generate_reserves(put,label)
label('tc1805.1.title','Перейти Инн?','Cross the Inn?')
label('tc1805.1.desc','Мак предлагает войти в Баварию до прибытия русских войск. Промедление даст Наполеону время подтянуть корпуса, но в одиночку мы рискуем попасть в окружение.','Mack proposes marching into Bavaria before Russian reinforcements arrive. Delay gives Napoleon time to concentrate his corps, but an isolated army risks encirclement.')
label('tc1805.1.a','Вступить в Баварию','March into Bavaria')
label('tc1805.1.b','Дождаться русских войск','Wait for the Russians')
put('in_game/events/coalition.txt','''
namespace = tc1805
tc1805.1 = {
    type = country_event
    title = tc1805.1.title
    desc = tc1805.1.desc
    outcome = neutral
    illustration_tags = { 10 = regular 10 = exterior }
    fire_only_once = yes
    trigger = {
        tag = HAB
        has_global_variable = tc_ready
        has_country_modifier = nw_member
        c:FRA ?= { var:nw_unity >= 40 }
        exists = c:UBV
        NOT = { is_at_war_with = c:UBV }
    }
    option = {
        name = tc1805.1.a
        ai_chance = {
            base = 60
            modifier = { factor = 2 c:RUS ?= { has_country_modifier = nw_member } }
            modifier = { factor = 0.2 manpower_percentage < 0.25 }
        }
        declare_war_with_cb = {
            target = c:UBV
            target_province = c:UBV.capital.province
            type = casus_belli:cb_conquer_province
        }
    }
    option = {
        name = tc1805.1.b
        ai_chance = { base = 40 }
    }
}
''')
from history1805 import histories
histories(root,maps.parents[1],read,put,label,owner,europe,targets)
from napoleon import generate
generate(put,label)
for lang,strings in loc.items():
    for k in 'french_finance hab_district gbr_district austrian_finance british_finance qing_finance logistics budget levy prefecture excise'.split():
        strings['STATIC_MODIFIER_NAME_tc_'+k]=strings['tc_'+k]
    text=read(src/f'main_menu/localization/{lang}/nsd_scenarios_l_{lang}.yml')
    for k,_,_ in cards:strings[k+'_1805_scenario']=re.search(k+r'_1807_scenario: (".*")',text)[1].strip('"')
    put(f'main_menu/localization/{lang}/coalition_l_{lang}.yml','l_'+lang+':\n'+''.join(f' {k}: "{v}"\n' for k,v in strings.items()))
# Keep the original internal flag and template keys for compatibility.
for p in src.rglob('*'):
    if not p.is_file():continue
    path=p.relative_to(src).as_posix()
    if path.startswith('main_menu/setup/1807/'):
        t=data.get(p.name[:2],read(p)) if p.name!='04_religious_orders.txt' else read(p)
        put(folder+p.name,t)
    elif path.startswith('main_menu/setup/templates/nsd1807_'):
        put(path,read(p))
    elif path.startswith('main_menu/localization/') and p.parts[-2] in ['english','russian','replace'] and not re.search('intro_|country_history|scenarios|bookmarks',path):
        if '/english/' in path or '/russian/' in path:put(path,read(p))
    elif path.endswith('bookmark_1807.dds'):
        dest=out/path.replace('1807','1805')
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(p,dest)
    elif path.startswith('in_game/') and 'nsd_intro_' not in path and 'country_history.txt' not in path:
        t=read(p)
        if p.name=='nsd_advances.txt':
            t=t[t.index('nsd_advances_1807_'):t.index('nsd_advances_1821_')]
        if p.name=='nsd_start_dates.txt':
            begin=t.rindex('if = {',0,t.index('current_date = 1807.7.9'))
            t=t[:t.index('if = {')]+inner(t,begin)+'\n\t}\n}\n'
            t=apply_regions(t)
        t=t.replace('c:SAX ?= { create_union = c:POL }','c:GBR ?= { create_union = c:HAN }')
        if '/advances/' in path:
            t=re.sub(r'(?m)^[ \t]*current_date = (1444\.11\.11|1492\.1\.2|1579\.2\.23|1618\.5\.23|1701\.9\.1|1776\.7\.4|1792\.4\.20|1821\.3\.25)\s*$','',t)
        put(path,t.replace('1807.7.9',date).replace('1807.8.9','1805.10.1'))
put('main_menu/common/static_modifiers/coalition.txt','''
tc_french_finance = {
    game_data = { category = country }
    tax_income_efficiency = 1.48
    army_maintenance_efficiency = 0.20
    navy_maintenance_efficiency = 0.20
    global_production_efficiency = 0.10
    global_sailors_modifier = 0.06
}
tc_austrian_finance = {
    game_data = { category = country }
    tax_income_efficiency = 1.45
    army_maintenance_efficiency = 0.35
    navy_maintenance_efficiency = 0.20
    global_production_efficiency = 0.10
}
tc_british_finance = {
    game_data = { category = country }
    tax_income_efficiency = 1.12
    army_maintenance_efficiency = 0.20
    navy_maintenance_efficiency = 0.20
    global_production_efficiency = 0.10
}
tc_hab_district = {
    game_data = { category = location }
    local_max_control = 0.57
}
tc_gbr_district = {
    game_data = { category = location }
    local_max_control = 0.26
}
tc_qing_finance = {
    game_data = { category = country }
    tax_income_efficiency = -0.75
    global_production_efficiency = -0.12
    global_raw_material_output = -0.12
    global_max_control = -0.06
}
tc_prefecture = {
    game_data = { category = location }
    local_proximity_source = 65
}
tc_logistics = {
    game_data = { category = country }
    global_production_efficiency = 0.30
    global_raw_material_output = 0.25
    global_max_control = 0.15
    global_monthly_control = 0.004
    tax_income_efficiency = 0.65
    global_estate_max_tax = 0.05
    global_manpower_modifier = 0.45
    global_sailors_modifier = 0.35
    army_maintenance_efficiency = 0.50
    navy_maintenance_efficiency = 0.50
    army_heavy_infantry_maintenance_cost_modifier = -0.50
    army_light_infantry_maintenance_cost_modifier = -0.50
    army_heavy_cavalry_maintenance_cost_modifier = -0.45
    army_light_cavalry_maintenance_cost_modifier = -0.45
    army_artillery_maintenance_cost_modifier = -0.45
    navy_heavy_ship_maintenance_cost_modifier = -0.50
    navy_light_ship_maintenance_cost_modifier = -0.50
    navy_transport_maintenance_cost_modifier = -0.45
    fort_maintenance_efficiency = 0.25
}
tc_excise = {
    game_data = { category = country }
    tax_income_efficiency = 0.50
}
tc_budget = {
    game_data = { category = country }
    army_maintenance_efficiency = 0.20
    navy_maintenance_efficiency = 0.20
    global_production_efficiency = 0.10
    tax_income_efficiency = 0.30
}
tc_levy = {
    game_data = { category = country }
    global_manpower_modifier = 0.60
    global_sailors_modifier = 0.40
}
''')
tech='conscription_center unlock_fusiliers unlock_sharpshooters unlock_light_dragoons unlock_cuirassiers unlock_flying_battery grand_shipyard unlock_threedecker unlock_heavy_frigate unlock_merchantman gun_factory firearms_factory textile_mill'.split()
tech.extend('iron_mill steel_mill paper_mill naval_supplies_mill furniture_mill glass_mill tannery_mill putrefaction_mill'.split())
tech.extend('grand_marketplace brewery_mill distiller_mill dyes_mill fine_cloth_mill pottery_mill printing_mill weapon_factory winery_manufactory'.split())
startup=[]
for k in targets:
    available=tech if k not in ['TUR','IRA','QNG'] else 'conscription_center unlock_musketeers unlock_royal_mortar unlock_gallop_cavalry grand_shipyard'.split()
    if k=='QNG':
        available='barracks training_fields unlock_musketeers unlock_royal_mortar unlock_gallop_cavalry'.split()
    advances='\n'.join('if = { limit = { NOT = { has_advance = '+a+'_advance } } research_advance = advance_type:'+a+'_advance }' for a in available)
    if k in ('SPA','RUS'):
        advances+='\nif = { limit = { NOT = { has_advance = coal_improvements_absolutism } } research_advance = advance_type:coal_improvements_absolutism }'
    startup.append('c:'+k+' ?= {\n'+advances+'''
    add_country_modifier = { modifier = tc_logistics years = -1 mode = add_and_extend }
    tc_setup_economy = yes
    add_gold = { value = monthly_income_trade_and_tax multiply = 6 }
    add_sailors = { value = monthly_sailors multiply = 12 }
}''')
put('in_game/common/scripted_effects/tc_economy.txt','''
tc_setup_economy = {
    if = {
        limit = { tag = QNG NOT = { has_country_modifier = tc_qing_finance } }
        add_country_modifier = { modifier = tc_qing_finance years = -1 mode = add_and_extend }
    }
    if = {
        limit = { NOT = { has_variable = tc_fiscal_03 } }
        set_variable = tc_fiscal_03
        if = {
            limit = { tag = FRA }
            if = { limit = { has_country_modifier = tc_budget } remove_country_modifier = tc_budget }
            if = { limit = { has_country_modifier = tc_excise } remove_country_modifier = tc_excise }
        }
        if = { limit = { tag = FRA } add_country_modifier = { modifier = tc_french_finance years = -1 mode = add_and_extend } }
        if = { limit = { tag = HAB } add_country_modifier = { modifier = tc_austrian_finance years = -1 mode = add_and_extend } }
        if = { limit = { tag = GBR } add_country_modifier = { modifier = tc_british_finance years = -1 mode = add_and_extend } }
    }
    if = {
        limit = { NOT = { has_variable = tc_economy_initialized } }
        set_variable = tc_economy_initialized
        every_owned_location = {
            if = {
                limit = { is_core_of = owner continent = owner.capital.continent }
                if = {
                    limit = { population >= 40 is_city = yes is_capital = no }
                    add_location_modifier = { modifier = tc_prefecture years = -1 mode = add_and_extend }
                }
                if = {
                    limit = { local_control < 0.45 }
                    change_control = 0.40
                }
                else_if = {
                    limit = { local_control < 0.75 }
                    change_control = 0.18
                }
            }
''' + '\n'.join('''
            if = {
                limit = { population >= %d rgo_level < %d is_full_expanded_rgo = no }
                change_max_raw_material_workers = 1
            }''' % (threshold, level) for level,threshold in enumerate((1,8,20,20,40,40,40,40,80,80),1)) + '''
        }
    }
    if = {
        limit = { OR = { tag = HAB tag = GBR } NOT = { has_variable = tc_fiscal_06 } }
        set_variable = tc_fiscal_06
        if = { limit = { has_country_modifier = tc_budget } remove_country_modifier = tc_budget }
        if = { limit = { has_country_modifier = tc_excise } remove_country_modifier = tc_excise }
''' + ''.join(f'''
        if = {{
            limit = {{ tag = {tag} }}
            every_owned_location = {{
                limit = {{ continent = continent:europe }}
                add_location_modifier = {{ modifier = tc_{tag.lower()}_district years = -1 mode = add_and_extend }}
                if = {{
                    limit = {{ local_control < {floor} }}
                    change_control = {{ value = {floor} subtract = local_control }}
                }}
            }}
        }}
''' for tag,floor in [('HAB','0.77'),('GBR','0.43')]) + '''
    }
}
''')
put('in_game/common/on_action/coalition.txt','''
on_location_changed_owner = { on_actions = { tc_clear_district } }
tc_clear_district = {
 effect = {
    if = { limit = { has_location_modifier = tc_hab_district } remove_location_modifier = tc_hab_district }
    if = { limit = { has_location_modifier = tc_gbr_district } remove_location_modifier = tc_gbr_district }
 }
}
on_game_started_after_lobby = { on_actions = { tc_start } }
tc_start = {
 effect = {
    if = {
        limit = { has_global_variable = nsd_start_1807 NOT = { has_global_variable = tc_ready } }
        set_global_variable = tc_ready
        c:HAB ?= { trigger_event_non_silently = { id = tc1805.1 days = 7 } }
'''+'\n'.join(startup+fleet)+'''
        c:FRA ?= { nw_begin = yes }
        every_country = {
            limit = { num_locations > 0 }
            tc_schedule_reserve = yes
        }
    }
 }
}
monthly_country_pulse = { on_actions = { tc_economy } }
tc_economy = {
 effect = {
    if = {
        limit = { has_global_variable = tc_ready has_country_modifier = tc_logistics }
        # Migrate 0.1 campaigns only once. Never rerun fleet or treasury setup.
        if = {
            limit = { OR = {
                NOT = { has_variable = tc_fiscal_03 }
                AND = { tag = QNG NOT = { has_country_modifier = tc_qing_finance } }
                AND = { OR = { tag = HAB tag = GBR } NOT = { has_variable = tc_fiscal_06 } }
            } }
            tc_setup_economy = yes
        }
        if = {
            limit = { NOT = { tag = FRA } NOT = { tag = QNG } NOT = { tag = HAB } NOT = { tag = GBR } monthly_balance < 0 has_country_modifier = tc_budget NOT = { has_country_modifier = tc_excise } }
            add_country_modifier = { modifier = tc_excise months = 3 mode = add_and_extend }
        }
        if = {
            limit = { NOT = { tag = FRA } NOT = { tag = QNG } NOT = { tag = HAB } NOT = { tag = GBR } monthly_balance < 0 NOT = { has_country_modifier = tc_budget } }
            add_country_modifier = { modifier = tc_budget months = 6 mode = add_and_extend }
        }
        if = {
            limit = { NOT = { AND = { tag = FRA nw_active = yes } } OR = { monthly_manpower < 0 monthly_sailors < 0 } NOT = { has_country_modifier = tc_levy } }
            add_country_modifier = { modifier = tc_levy months = 6 mode = add_and_extend }
        }
    }
 }
}
''')
for p in list((out/folder).glob('*.txt'))+[out/'in_game/common/on_action/coalition.txt',out/'in_game/events/coalition.txt',out/'in_game/common/on_action/nsd_start_dates.txt']:
    t=read(p)
    assert t.count('{')==t.count('}'),p
assert len(pops)==len(re.findall(r'(?m)^\t\w+ = \{',read(old/'06_pops.txt')))
assert all((out/('main_menu/setup/templates/'+i+'.txt')).is_file() for i in re.findall(r'include = "(\w+)"',data['10']))
actual={}
for k,t in records(data['10'],2).items():
    for _,ls in re.findall(pattern,t):
        for l in ls.split():
            assert l not in actual,l
            actual[l]=k
assert owner==actual
print('Locations:',len(owner),'changed:',sum(original[l]!=k for l,k in owner.items()))
print('People:',roles,'armies:',len(armies),'leaders:',len(leaders),'ports:',len(ports))
report=['Country,Nominal_thousands,Planned_ships,Recruitment_levels,New_industrial_levels']
for k in targets:
    report.append(f'{k},{strength[k]:.1f},{naval[k]},{sum(v for l,v in levels.items() if owner[l]==k)},{industry[k]}')
(root/'balance.csv').write_text('\n'.join(report)+'\n',encoding='utf-8',newline='\n')
print('\n'.join(report))
