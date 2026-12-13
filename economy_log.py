"""Read completed monthly accounts of a November or December 1805 EU5 1.4 save."""
import sys,csv,datetime
import os,pathlib,zipfile,struct,re
z=zipfile.ZipFile(sys.argv[1])
a,b=[z.read(k) for k in z.namelist()]
i=5;names=[]
while i<len(b):
 n=int.from_bytes(b[i:i+2],'little');i+=2;names.append(b[i:i+n].decode('utf8','replace'));i+=n
def key(k):
 j=names.index(k);return (b'\x5a\r'+bytes([j])) if j<256 else struct.pack('<HH',0xd5b,j)
days=int.from_bytes(a[12:16],'little')//24
date=datetime.date(days//365-5000,1,1)+datetime.timedelta(days=days%365)
assert date.year==1805 and date.month in (11,12) and 'tc_ready' in names,date
def value(i):
 t=int.from_bytes(a[i:i+2],'little')-0xd47
 assert 0<=t<14,t
 n=t%7
 return (-1 if t>=7 else 1)*int.from_bytes(a[i+2:i+2+n],'little'),i+2+n
def field(k,i):
 j=a.find(key(k)+b'\1\0',i,i+24000)
 if j<0:raise ValueError(k)
 return j+len(key(k))+2
def report(tag,breakdown=False):
 original=tag
 ref=b'>\r'+struct.pack('<H',names.index(tag))
 short=b'@\r'+bytes([names.index(tag)]) if names.index(tag)<256 else ref
 i=a.find(key('definition')+b'\1\0'+short+key('type'))
 if tag in ('UBV','NAP'):
  alias={'UBV':'BAV','NAP':'TWS'}[tag]
  if alias in names:
   changed=a.find(key('flag')+b'\1\0>\r'+struct.pack('<H',names.index(alias))+key('definition')+b'\1\0'+short)
   if changed>=0:tag,i=alias,changed
 if i<0:raise ValueError(tag)
 e=field('expense',i)
 exp,end=value(e)
 inc,j=value(field('income',i))
 assert j==field('monthly_gold',i)-6 and end==field('income',i)-6
 def arr(k):
  q=field(k,i)+2
  vals=[]
  while a[q:q+2]!=b'\4\0':
   x,q=value(q);vals.append(x)
  return vals
 incomes=arr('monthly_gold');balances=arr('recent_balance')
 assert incomes[-1]==inc and inc-exp==balances[-1] and len(balances)==date.month-9
 if breakdown:
  military=[value(field('last_months_'+kind+'_maintenance',i))[0] for kind in ('army','navy','fort')]
  assert 0<=sum(military)<=exp
  return [date.isoformat(),tag,*[f'{x/100000:.2f}'.replace('.',',') for x in (inc,exp,*military,exp-sum(military),balances[-1])]]
 return [original,tag,*[round(x/100000,2) for x in (inc,exp,*balances,value(field('last_months_tax_income',i))[0])]]

folder=pathlib.Path(__file__).resolve().parent
if sys.argv[2:]==['--maintenance']:
 w=csv.writer(sys.stdout,delimiter=';',lineterminator='\n')
 w.writerow(['Save','Tag','Income','Expense','Army','Navy','Forts','Other expenses','Balance'])
 for tag in ('HAB','GBR'):
  w.writerow(report(tag,breakdown=True))
 sys.exit(0)
rows=[report(r['Country']) for r in csv.DictReader((folder/'balance.csv').open())]
if date.month==11:
 with (folder/'comparison_1805_12.csv').open(encoding='utf-8-sig') as f:
  old={r['Тег']:(r['Страна'],float(r['Баланс октября'].replace(',','.'))) for r in csv.DictReader(f,delimiter=';')}
 with (folder/'accounts_040_october.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';',lineterminator='\n')
  w.writerow(['Дата сохранения','Страна','Тег','Доход октября','Расход октября','Налоги октября','Баланс сентября','Баланс октября','Октябрь в 0.3.0','Изменение баланса'])
  for original,tag,inc,exp,sep,october,tax in sorted(rows,key=lambda r:-r[5]):
   name,prev=old[tag]
   w.writerow([date.isoformat(),name,tag,*[f'{x:.2f}'.replace('.',',') for x in (inc,exp,tax,sep,october,prev,october-prev)]])
 print(date,len(rows),'countries verified')
 sys.exit(0)
with (folder/'comparison_1805_12.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';',lineterminator='\n')
 country='Франция|Россия|Австрия|Венгрия|Пруссия|Великобритания|Испания|Османская империя|Швеция|Дания|Бавария|Вюртемберг|Саксония|Баден|Италия|Нидерланды|Королевство Обеих Сицилий|Португалия|США|Персия|Империя Цин'.split('|')
 with (folder/'accounts_1805_12.csv').open(encoding='utf-8-sig') as old:
  baseline={r[1]:(name,float(r[6].replace(',','.'))) for name,r in zip(country,list(csv.reader(old,delimiter=';'))[1:],strict=True)}
 w.writerow(['Дата сохранения','Страна','Тег','Доход ноября','Расход ноября','Баланс сентября','Баланс октября','Баланс ноября','Налоги ноября','Ноябрь в 0.2.0','Изменение баланса'])
 for original,tag,*nums in sorted(rows,key=lambda r:-r[6]):
  name,prev=baseline[original]
  w.writerow([date.isoformat(),name,tag,*[f'{x:.2f}'.replace('.',',') for x in (*nums,prev,nums[4]-prev)]])
print(date,len(rows),'countries verified')
