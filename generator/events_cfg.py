import datetime
Y=datetime.date.today().year+1   # include this year's events
WM=['I','2','III','IV','V','VI','VII','VIII','IX','X','XI','XII','13','XIV','XV','2000','X-Seven','X8','XIX','XX','21','22','23','XXIV','25','XXVI','XXVII','XXVIII','29','XXX','31','32','33','34','35','36','37','38','39','XL','41','42']
EVENTS=[]
WM+= [str(n) for n in range(len(WM)+1, Y-1984)]   # WrestleMania 43, 44... added automatically
for n,s in enumerate(WM,1): EVENTS.append(('wm%d'%n,'WrestleMania %d'%n,'WrestleMania '+s,'results',1))
for y in range(1988,Y): EVENTS.append(('rr%d'%y,'the %d Royal Rumble'%y,'Royal Rumble (%d)'%y,'rumble',1))
for y in range(1988,Y): EVENTS.append(('ss%d'%y,'SummerSlam %d'%y,'SummerSlam (%d)'%y,'results',2))
for y in range(1987,Y): EVENTS.append(('sv%d'%y,'Survivor Series %d'%y,'Survivor Series (%d)'%y,'results',2))
for y in range(1983,2001): EVENTS.append(('sc%d'%y,'Starrcade %d'%y,'Starrcade (%d)'%y,'results',3))
for y in [2018]+list(range(2023,Y)): EVENTS.append(('ai%d'%y,'All In %d'%y,'All In (%d)'%y,'results',3))
for y in range(2019,Y): EVENTS.append(('don%d'%y,'Double or Nothing %d'%y,'Double or Nothing (%d)'%y,'results',3))
