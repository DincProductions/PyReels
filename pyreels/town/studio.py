"""Small Windows-friendly shot inspector and export panel. All GL calls stay on the UI thread."""
from pathlib import Path
import json
import time
import queue
from copy import deepcopy
from pyreels.scene import History
from .curves import open_curve
import sys
import subprocess
import threading
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
from PIL import Image,ImageTk
from .director import TownRenderer,old,BigEye,overlays
from .timeline import Project,ACTIONS,MOODS

ROOT=Path(__file__).resolve().parent
BG='#111318'
FG='#e8ebf1'
ACCENT='#56ebce'

class Studio:
    def __init__(self,root):
        self.root=root
        self.playing=False
        self.play_timer=None
        root.title('In My Town  /  PyReels 1.4')
        root.configure(bg=BG)
        root.resizable(False,False)
        self.screen=tk.Label(root,bg='#090c10',borderwidth=0)
        self.screen.grid(row=0,column=0,padx=16,pady=16)
        panel=tk.Frame(root,bg=BG,width=386,height=632)
        panel.grid(row=0,column=1,padx=(0,18),sticky='nsew',pady=16)
        panel.grid_propagate(False)
        panel.columnconfigure((0,1),weight=1,uniform='col')
        def label(row,s,col=0,span=2,color=FG,size=10):
            w=tk.Label(panel,text=s,bg=BG,fg=color,font=('Segoe UI',size,'bold'),anchor='w')
            w.grid(row=row,column=col,columnspan=span,sticky='ew',pady=(6,3))
            return w
        def button(row,col,s,fn,span=1):
            w=tk.Button(panel,text=s,command=fn,font=('Segoe UI',10),bg='#272d39',fg=FG,activebackground=ACCENT,
                        relief='flat',borderwidth=0,cursor='hand2',pady=6)
            w.grid(row=row,column=col,columnspan=span,sticky='ew',padx=2,pady=3)
            return w
        def combo(row,col,opts,fn=None):
            w=ttk.Combobox(panel,values=opts,state='readonly',width=14)
            w.grid(row=row,column=col,sticky='ew',padx=3,pady=3)
            if opts:w.current(0)
            if fn:w.bind('<<ComboboxSelected>>',fn)
            return w
        label(0,'IN MY TOWN   /   STUDIO  1.4',color=ACCENT,size=14)
        button(1,0,'JSON aç',self.open)
        button(1,1,'Big Eye 005',lambda:self.load(None))
        self.name=label(2,'')
        self.time=tk.Scale(panel,orient='horizontal',from_=0,to=1,resolution=.001,showvalue=False,
                           bg=BG,troughcolor='#303946',activebackground=ACCENT,highlightthickness=0,
                           command=self.scrub)
        self.time.bind('<Button-1>',lambda event:self.stop())
        self.time.grid(row=3,column=0,columnspan=2,sticky='ew')
        button(4,0,'‹  Önceki kare',lambda:self.time.set(self.time.get()-1/int(self.fps.get())))
        button(4,1,'Sonraki kare  ›',lambda:self.time.set(self.time.get()+1/int(self.fps.get())))
        label(5,'Oyuncu',0,1)
        label(5,'Saç',1,1)
        self.who=combo(6,0,[],self.sync)
        from pyreels.character import HAIRCUTS
        self.hair=combo(6,1,list(HAIRCUTS))
        label(7,'Hareket',0,1)
        label(7,'İfade',1,1)
        self.motion=combo(8,0,sorted(ACTIONS))
        self.mood=combo(8,1,['Zaman çizelgesi']+list(MOODS))
        self.apply_btn=button(9,0,'Plana uygula',self.apply)
        self.save_btn=button(9,1,'JSON kopyası kaydet',self.save)
        label(10,'Çıktı genişliği',0,1)
        label(10,'Kare / sn',1,1)
        self.width=combo(11,0,['720','1080','540','360'])
        self.fps=combo(11,1,['30','24','60'])
        self.clean=tk.BooleanVar()
        tk.Checkbutton(panel,text='Yazısız çıktı',variable=self.clean,command=self.preview,bg=BG,fg=FG,
                       selectcolor=BG,activebackground=BG,activeforeground=FG).grid(row=12,column=0,sticky='w')
        button(12,1,'Yeniden yükle',lambda:self.load(self.path))
        self.export_btn=button(13,0,'MP4 oluştur',self.export,2)
        self.status=label(14,'',color=ACCENT)
        self.play_btn=button(15,0,'▶  Oynat',self.play)
        self.loop=tk.BooleanVar(value=True)
        tk.Checkbutton(panel,text='Planı tekrarla',variable=self.loop,bg=BG,fg=FG,selectcolor=BG,
                       activebackground=BG,activeforeground=FG).grid(row=15,column=1,sticky='w')
        button(16,0,'Hareket listesi',lambda:self.load(ROOT/'motion_lab.json'))
        button(16,1,'RC Demo',lambda:self.load(ROOT/'rc.json'))
        self.pack=tk.BooleanVar()
        self.phones=tk.BooleanVar()
        for col,(title,flag) in enumerate([('Sırt çantası',self.pack),('Kulaklık',self.phones)]):
            tk.Checkbutton(panel,text=title,variable=flag,bg=BG,fg=FG,selectcolor=BG,activebackground=BG,
                           activeforeground=FG).grid(row=17,column=col,sticky='w')
        self.root.bind('<Control-space>',lambda event:self.play())
        self.root.bind('<Control-Right>',lambda event:self.step_shot(1))
        self.root.bind('<Control-Left>',lambda event:self.step_shot(-1))
        self.build_tracks()
        root.bind('<Control-z>',lambda e:self.restore(False))
        root.bind('<Control-y>',lambda e:self.restore(True))
        root.bind('<Control-g>',lambda e:open_curve(self))
        root.bind('<Control-d>',lambda e:self.direct())
        menu=tk.Menu(root)
        menu.add_command(label='Yönetmen komutu   Ctrl+D',command=self.direct)
        from .studio_people import menus,Sound
        menus(self,menu)
        self.sound=Sound()
        root.configure(menu=menu)
        self.events=queue.Queue()
        self.timer=None
        self.engine=old.setup_engine(324,576,TownRenderer)
        self.path=None
        self.dirty=False
        self.running=False
        self.load(ROOT/'motion_lab.json')
        self.root.protocol('WM_DELETE_WINDOW',self.close)
        self.root.after(200,self.poll)

    def build_tracks(self):
        box=tk.Frame(self.root,bg='#191e26',width=264,height=632)
        box.grid(row=0,column=2,padx=(0,16),pady=16,sticky='ns')
        box.pack_propagate(False)
        def label(text):
            tk.Label(box,text=text,fg=ACCENT,bg='#191e26',font=('Segoe UI',10,'bold')).pack(anchor='w',padx=12,pady=(12,6))
        label('PLANLAR')
        self.listing=tk.Listbox(box,selectbackground=ACCENT,selectforeground=BG,bg=BG,fg=FG,
                    relief='flat',highlightthickness=0,exportselection=False,height=12,font=('Segoe UI',10))
        self.listing.pack(fill='both',expand=True,padx=10)
        self.listing.bind('<ButtonRelease-1>',self.choose)
        self.listing.bind('<Return>',self.choose)
        label('EKLEM ANAHTARI')
        joints=['head_pitch','head_yaw','head_roll','spine_pitch','spine_yaw','spine_roll','hip_y','hip_x']
        for s in ('l','r'):
            joints.extend(s+'_'+k for k in ('sh_x','sh_y','sh_z','elbow','lift','wrist','twist','bank','curl','spread',
                'thumb_1','thumb_2','index','middle','ring','little','knee','ankle'))
        self.joint=ttk.Combobox(box,values=joints,state='readonly')
        self.joint.current(0)
        self.joint.pack(fill='x',padx=10)
        self.joint.bind('<<ComboboxSelected>>',self.track_value)
        self.scalar=tk.Scale(box,orient='horizontal',from_=-3.14,to=3.14,resolution=.01,
                    bg='#191e26',fg=FG,highlightthickness=0,troughcolor=BG,activebackground=ACCENT)
        self.scalar.pack(fill='x',padx=10)
        for title,command in [('Buraya anahtar koy',lambda:self.keyframe(False)),('Bu anahtarı sil',lambda:self.keyframe(True))]:
            tk.Button(box,text=title,command=command,font=('Segoe UI',10),bg='#303949',fg=FG,
                      activebackground=ACCENT,relief='flat',pady=5).pack(fill='x',padx=10,pady=3)
        tools=ttk.Frame(box)
        tools.pack(fill='x',padx=10,pady=2)
        for title,fn in [('Geri al',lambda:self.restore(False)),('Yinele',lambda:self.restore(True)),('Eğri',lambda:open_curve(self))]:
            ttk.Button(tools,text=title,command=fn,width=8).pack(side='left',expand=True,fill='x')
        self.key_info=tk.Label(box,text='',bg='#191e26',fg=FG,wraplength=228,justify='left',anchor='w')
        self.key_info.pack(fill='x',padx=10,pady=8)

    def direct(self,text=None):
        from .automation import edit
        from pyreels.scene import Edit,Group
        from tkinter.simpledialog import askstring
        if not self.path or self.shot is None:return
        self.stop()
        if text is None:
            text=askstring('Yönetmen','Kamerayı yavaşça yaklaştır, oyuncu sevinsin',parent=self.root)
        if not text:return
        idx=self.who.current()
        camera=self.shot['camera']
        actor=self.shot['actors'][idx] if idx>=0 else {}
        proposal=dict(camera=deepcopy(camera),actors=[deepcopy(actor)],duration=self.shot['duration'])
        edit(proposal,text)
        changes=[]
        for before,after in [(camera,proposal['camera']),(actor,proposal['actors'][0])]:
            if before and before!=after:changes.append(Edit(before,deepcopy(before),after))
        if not changes:
            self.status.configure(text='Uygulanabilir komut bulunamadı.')
            return
        self.history.execute(Group(changes))
        self.dirty=True
        self.sync()
        self.preview()
        self.status.configure(text='Komut uygulandı. Ctrl+Z ile geri al.')
    def choose(self,event):
        selection=self.listing.curselection()
        if not selection or not self.path:return
        self.stop()
        t,s=self.scene.shots[selection[0]]
        self.time.set(t+min(.36,s['duration']*.21))
        self.preview()

    def track_value(self,*_):
        if not self.path or self.who.current()<0:
            self.key_info.configure(text='Eklem ayarları JSON projelerinde kullanılabilir.')
            return
        from .timeline import at
        name=self.joint.get()
        a=self.shot['actors'][self.who.current()]
        p=a.get('pose',{}).get(name)
        if name.endswith(('_curl','_index','_ring','_middle','_little')):rng=(0,1)
        elif name.endswith(('_lift','_spread')):rng=(-.18,.25)
        elif name.endswith(('_elbow','_knee')):rng=(0.,2.7)
        elif name in ('hip_x','hip_y'):rng=(-.6,.4)
        else:rng=(-3.14,3.14)
        self.scalar.configure(from_=rng[0],to=rng[1])
        self.scalar.set(0 if p is None else float(at(p,self.local)))
        stamps=', '.join(f'{x[0]:.2f}' for x in p) if isinstance(p,list) else ('Otomatik' if p is None else 'Sabit')
        self.key_info.configure(text=f'{self.local:.2f} sn   /   {stamps[:60]}')

    def restore(self,redo):
        self.stop()
        if self.history.redo() if redo else self.history.undo():
            self.dirty=True
            self.sync()
            self.preview()

    def keyframe(self,delete):
        if not self.path or self.who.current()<0:return
        value=self.scalar.get()
        self.stop()
        a=self.shot['actors'][self.who.current()]
        name=self.joint.get()
        before=deepcopy(a)
        pose=a.setdefault('pose',{})
        old=pose.get(name)
        curve=old if isinstance(old,dict) else None
        if curve:old=curve['keys']
        if delete and not isinstance(old,list):return
        track=old if isinstance(old,list) else ([] if old is None else [[0.,old]])
        track=[row for row in track if abs(row[0]-self.local)>.0051]
        if not delete:track.append([round(self.local,4),value])
        if track:pose[name]=dict(curve,keys=sorted(track)) if curve else sorted(track)
        else:pose.pop(name,None)
        self.history.record(a,before,'Keyframe')
        self.dirty=True
        self.preview()

    def step_shot(self,step):
        self.stop()
        if not self.path:return
        times=[t for t,_ in self.scene.shots]
        i=max(i for i,t in enumerate(times) if t<=self.time.get())
        self.time.set(times[(i+step)%len(times)]+.01)
        self.preview()

    def stop(self):
        self.sound.stop()
        self.playing=False
        self.play_btn.configure(text='▶  Oynat')
        if getattr(self,'shot',None):self.track_value()
        if self.play_timer:
            self.root.after_cancel(self.play_timer)
            self.play_timer=None

    def play(self):
        if self.playing:
            self.stop()
            return
        self.playing=True
        self.play_btn.configure(text='Ⅱ  Duraklat')
        self.lo,self.hi=0.,self.scene.duration
        if self.path and self.loop.get():
            self.lo,s=next(pair for pair in reversed(self.scene.shots) if pair[0]<=self.time.get())
            self.hi=self.lo+s['duration']
        self.play_audio(self.time.get())
        self.zero=time.monotonic()-self.time.get()
        self.tick()

    def play_audio(self,start):
        try:self.sound.start(getattr(self.scene,'audio',None),start,self.hi)
        except Exception as exc:self.status.configure(text=str(exc)[:48])

    def tick(self):
        if not self.playing:return
        t=time.monotonic()-self.zero
        if t>=self.hi:
            if not self.loop.get():
                self.stop()
                return
            t=self.lo+(t-self.lo)%(self.hi-self.lo)
            self.zero=time.monotonic()-t
            self.play_audio(t)
        self.time.set(min(t,self.hi-.01))
        self.preview()
        self.play_timer=self.root.after(12,self.tick)

    def close(self):
        if self.dirty and not messagebox.askyesno('Studio','Kaydedilmeyen değişiklikler silinsin mi?'):return
        if self.running and not messagebox.askyesno('Studio','Render arka planda sürerken pencere kapatılsın mı?'):return
        self.sound.reset()
        self.root.destroy()

    def open(self):
        f=filedialog.askopenfilename(initialdir=ROOT,filetypes=[('Proje','*.json')])
        if f:self.load(Path(f))

    def load(self,path):
        self.stop()
        if self.dirty and not messagebox.askyesno('Studio','Kaydedilmeyen değişiklikler silinsin mi?'):return
        try:
            scene=Project(self.engine,path) if path else BigEye(self.engine,old.load_subtitles())
            scene.evaluate(0)
        except Exception as e:
            messagebox.showerror('Proje açılamadı',str(e))
            return
        self.history=History()
        self.sound.reset()
        self.scene,self.path=scene,path
        self.shot=None
        self.listing.delete(0,tk.END)
        if path:
            for i,(start,shot) in enumerate(scene.shots):
                title=shot.get('title') or (shot['actors'][0].get('action','idle') if shot['actors'] else shot['set'])
                self.listing.insert(tk.END,f'  {i+1:02}    {start:05.2f}     {title}')
        self.dirty=False
        self.time.configure(to=max(0,scene.duration-.01))
        self.time.set(0)
        for btn in (self.apply_btn,self.save_btn):
            btn.configure(state='normal' if path else 'disabled')
        self.preview()

    def scrub(self,*_):
        if self.playing:return
        if self.timer:self.root.after_cancel(self.timer)
        self.timer=self.root.after(48,self.preview)

    def sync(self,*_):
        if self.who.current()<0:return
        a=self.shot['actors'][self.who.current()]
        self.hair.set(a['_style'].haircut)
        self.motion.set(a.get('action','idle'))
        self.pack.set(a.get('pack',False))
        self.phones.set(a.get('headphones',False))
        self.mood.current(0)
        self.track_value()

    def preview(self):
        self.timer=None
        t=self.time.get()
        shot=None if not self.path else next(s for start,s in reversed(self.scene.shots) if start<=t)
        if self.path:
            slot=next(i for i,(start,s) in enumerate(self.scene.shots) if s is shot)
            self.local=t-self.scene.shots[slot][0]
            if self.shot is not shot:
                self.listing.selection_clear(0,tk.END)
                self.listing.selection_set(slot)
                self.listing.see(slot)
        if shot is not self.shot or shot is None:
            self.shot=shot
            self.who.configure(values=[a['id'] for a in shot['actors']] if shot else [])
            self.who.set('')
            if shot and shot['actors']:
                self.who.current(0)
                self.sync()
        if not self.playing:self.track_value()
        title=self.path.name if self.path else '005 • Big Eye'
        self.name.configure(text=f'{title[:25]}   /   {t:05.2f} s   /   {self.scene.duration:.2f} s')
        try:
            arr=self.engine.render_frame(*self.scene.evaluate(t),time_s=t)
            self.photo=ImageTk.PhotoImage(Image.fromarray(overlays(arr,t,self.scene,self.clean.get())))
            self.screen.configure(image=self.photo)
        except Exception as e:
            self.status.configure(text=str(e)[:48])

    def apply(self):
        if self.who.current()<0:return
        self.stop()
        from .timeline import outfit
        a=self.shot['actors'][self.who.current()]
        before=deepcopy(a)
        if a.get('action','idle')!=self.motion.get():a.pop('controller',None)
        a.update(haircut=self.hair.get(),action=self.motion.get(),pack=self.pack.get(),headphones=self.phones.get())
        if 'hair' in a:a['hair']=self.hair.get()
        if self.mood.current()>0:a['mood']=[[0,self.mood.get()]]
        if '_spec' in a:
            from pyreels.character import build_character
            a['hair']=self.hair.get()
            a['_spec']=build_character(a)
            a['_style']=a['_spec'].costume
        else:a['_style']=outfit(a)
        self.history.record(a,before,'Actor')
        self.dirty=True
        self.status.configure(text='Önizleme güncellendi. JSON kopyasını kaydet.')
        self.preview()

    def save(self):
        f=filedialog.asksaveasfilename(initialdir=self.path.parent,defaultextension='.json',filetypes=[('JSON','*.json')])
        if not f:return
        import copy,os
        data=copy.deepcopy(self.scene.data)
        for shot in data['shots']:
            for a in shot['actors']:
                a.pop('_spec',None)
                a.pop('_style',None)
            def rebase(record,k):
                if not record.get(k):return
                src=(self.scene.root/record[k]).resolve()
                try:record[k]=os.path.relpath(src,Path(f).parent)
                except ValueError:record[k]=str(src)
            for a in shot['actors']:rebase(a,'bvh')
            for item in shot.get('assets',[]):rebase(item,'src')
            rebase(shot,'hdri')
        for k in ('voice','audio','captions'):
            if data.get(k):
                src=(self.scene.root/data[k]).resolve()
                parent=Path(f).parent.resolve()
                if src.is_relative_to(parent):data[k]=str(src.relative_to(parent))
                elif k in ('voice','audio'):
                    from pyreels.dialogue import audio_copy
                    data[k]=audio_copy(src,parent)
                else:
                    import hashlib,shutil
                    dest=parent/('captions_'+hashlib.sha256(src.read_bytes()).hexdigest()[:16]+'.json')
                    if not dest.exists():shutil.copyfile(src,dest)
                    data[k]=dest.name
        Path(f).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
        self.dirty=False
        self.path=Path(f)
        self.status.configure(text='Kaydedildi')
        self.preview()

    def export(self):
        if self.dirty:
            self.save()
            if self.dirty:return
        f=filedialog.asksaveasfilename(initialdir=ROOT,defaultextension='.mp4',filetypes=[('MP4','*.mp4')])
        if not f:return
        cmd=[sys.executable,'-u','-m','pyreels.town.director','--output',f,'--width',self.width.get(),'--fps',self.fps.get()]
        if self.path:cmd+=['--project',str(self.path)]
        if self.clean.get():cmd+=['--clean']
        self.running=True
        self.export_btn.configure(state='disabled')
        self.status.configure(text='Render başlıyor…')
        def task():
            try:
                proc=subprocess.Popen(cmd,cwd=ROOT.parents[1],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',
                                      creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
                last=''
                for line in proc.stdout:
                    last=line.strip()
                    if 'frames |' in last:self.events.put((False,last))
                self.events.put((True,'Video hazır' if proc.wait()==0 else last))
            except Exception as e:self.events.put((True,str(e)))
        threading.Thread(target=task,daemon=False).start()

    def poll(self):
        while not self.events.empty():
            done,msg=self.events.get()
            self.status.configure(text=msg[:50])
            if done:
                self.running=False
                self.export_btn.configure(state='normal')
        self.root.after(200,self.poll)

if __name__=='__main__':
    root=tk.Tk()
    Studio(root)
    root.mainloop()
