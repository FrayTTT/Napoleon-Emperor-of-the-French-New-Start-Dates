"""Read the three completed monthly accounts of a December 1805 EU5 1.4 binary save."""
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
assert date.year==1805 and date.month==12 and 'tc_ready' in names,date
def value(i):
 t=int.from_bytes(a[i:i+2],'little')-0xd47
 assert 0<=t<14,t
 n=t%7
 return (-1 if t>=7 else 1)*int.from_bytes(a[i+2:i+2+n],'little'),i+2+n
def field(k,i):
 j=a.find(key(k)+b'\1\0',i,i+24000)
 if j<0:raise ValueError(k)
 return j+len(key(k))+2
def report(tag):
 ref=b'>\r'+struct.pack('<H',names.index(tag))
 i=a.find(key('definition')+b'\1\0'+ref+key('type'))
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
 assert incomes[-1]==inc and inc-exp==balances[-1] and len(balances)==3
 return [tag,*[round(x/100000,2) for x in (inc,exp,*balances,value(field('last_months_tax_income',i))[0])]]

folder=pathlib.Path(__file__).resolve().parent
rows=[report(r['Country']) for r in csv.DictReader((folder/'balance.csv').open())]
with (folder/'accounts_1805_12.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f,delimiter=';',lineterminator='\n')
 w.writerow(['Дата сохранения','Страна','Доход ноября','Расход ноября','Баланс сентября','Баланс октября','Баланс ноября','Налоги ноября'])
 for tag,*nums in rows:
  w.writerow([date.isoformat(),tag,*[f'{x:.2f}'.replace('.',',') for x in nums]])
print(date,len(rows),'countries verified')
