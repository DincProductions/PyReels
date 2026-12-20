"""Interactive channel graph. Drag a white key or a mint Bezier handle."""
import tkinter as tk
from tkinter import ttk
from copy import deepcopy
from pyreels.animation import sample

def open_curve(editor):
    if not editor.path or editor.who.current()<0:return
    editor.stop()
    node=editor.shot['actors'][editor.who.current()]
    joint=editor.joint.get()
    dur=editor.shot['duration']
    source=deepcopy(node.get('pose',{}).get(joint,editor.scalar.get()))
    mode='bezier'
    if isinstance(source,dict):mode=source.get('mode','bezier');source=source['keys']
    if not isinstance(source,list):source=[[0,source],[dur,source]]
    if len(source)==1:source.append([dur if source[0][0]<dur else 0,source[0][1]])
    pts=[list(row) if len(row)==3 else [*row,[.33,0,.67,1]] for row in sorted(source)]
    top=tk.Toplevel(editor.root)
    top.title('Eğri  /  '+joint)
    top.transient(editor.root)
    top.grab_set()
    canvas=tk.Canvas(top,width=684,height=342,bg='#0E1521',highlightthickness=0)
    canvas.pack()
    ctrl=ttk.Frame(top)
    ctrl.pack(fill='x')
    combo=ttk.Combobox(ctrl,values=['bezier','spline','linear','smooth','step'],state='readonly')
    combo.set(mode);combo.pack(side='left',padx=8,pady=8)
    low,high=float(editor.scalar.cget('from')),float(editor.scalar.cget('to'))
    def xy(x,y):return 45+600*x/dur,305-274*(y-low)/(high-low)
    marks=[]
    dragging=[]
    def spec():return {'mode':combo.get(),'keys':pts}
    def draw(*_):
        canvas.delete('all')
        marks.clear()
        for i in range(11):
            x=45+i*60
            canvas.create_line(x,31,x,305,fill='#263143')
            canvas.create_text(x,321,text=f'{dur*i/10:.2f}',fill='#A3B4C5')
        for i in range(9):
            v=low+(high-low)*i/8
            y=xy(0,v)[1]
            canvas.create_line(45,y,645,y,fill='#37445B')
            canvas.create_text(22,y,text=f'{v:.2f}',fill='#A3B4C5')
        canvas.create_line(*[coord for n in range(241) for coord in xy(dur*n/240,float(sample(spec(),dur*n/240)))],fill='#F4C263',width=2)
        def mark(x,y,i,h):
            marks.append((x,y,i,h))
            canvas.create_oval(x-5,y-5,x+5,y+5,fill='#5EF1CC' if h>=0 else '#FFFFFF')
        for i,(t,v,handles) in enumerate(pts):
            x,y=xy(t,v)
            if i+1<len(pts) and combo.get()=='bezier':
                b,w,_=pts[i+1]
                for j in (0,2):
                    px,py=xy(t+handles[j]*(b-t),v+handles[j+1]*(w-v))
                    canvas.create_line(*(xy(t,v) if not j else xy(b,w)),px,py,fill='#69ABBC')
                    mark(px,py,i,j)
            mark(x,y,i,-1)
    def begin(e):
        dragging[:]=[(i,j) for x,y,i,j in marks if (x-e.x)**2+(y-e.y)**2<100][:1]
    def move(e):
        if not dragging:return
        i,j=dragging[0]
        t=max(0,min(dur,(e.x-45)*dur/600))
        v=max(low,min(high,low+(305-e.y)*(high-low)/274))
        a,value,h=pts[i]
        if j==-1:
            lo,hi=(pts[i-1][0]+.001 if i else 0),(pts[i+1][0]-.001 if i+1<len(pts) else dur)
            pts[i][:2]=[max(lo,min(hi,t)),v]
        else:
            b,w,_=pts[i+1]
            h[j]=max(h[0] if j else 0,min(1 if j else h[2],(t-a)/(b-a)))
            if abs(w-value)>.00001:h[j+1]=min(2,max(-1,(v-value)/(w-value)))
        draw()
    def save():
        before=deepcopy(node)
        node.setdefault('pose',{})[joint]=spec()
        editor.history.record(node,before,'Curve')
        editor.dirty=True
        top.destroy()
        editor.preview()
    canvas.bind('<Button-1>',begin)
    canvas.bind('<B1-Motion>',move)
    combo.bind('<<ComboboxSelected>>',draw)
    ttk.Button(ctrl,text='Kaydet',command=save).pack(side='right',padx=8)
    draw()
