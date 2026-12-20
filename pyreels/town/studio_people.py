"""Studio commands for voices and character design."""
from pathlib import Path
from copy import deepcopy
import tkinter as tk
from tkinter import ttk,filedialog,messagebox,simpledialog
from pyreels.people import PEOPLE,FABRICS,MODELS
from pyreels.character import build_character
from pyreels.dialogue import voice_project,audio_copy

NAMES=('Kadın','Erkek','Kız çocuk','Erkek çocuk','Genç','Bebek','Yaşlı kadın','Yaşlı erkek')
LABELS=dict(zip(PEOPLE,NAMES))

def menus(studio,menu):
    people=tk.Menu(menu,tearoff=0)
    people.add_command(label='Karakter tasarla…',command=lambda:designer(studio))
    people.add_command(label='8 modelin demosunu aç',command=lambda:studio.load(Path(__file__).with_name('people.json')))
    people.add_command(label='Yüz ve saç demosu',command=lambda:studio.load(Path(__file__).with_name('portrait14.json')))
    menu.add_cascade(label='Karakter',menu=people)
    voice=tk.Menu(menu,tearoff=0)
    voice.add_command(label='Sesten yeni proje…',command=lambda:designer(studio,True))
    voice.add_command(label='Seçili oyuncuya ses bağla…',command=lambda:attach(studio))
    menu.add_cascade(label='ElevenLabs / Ses',menu=voice)
    menu.add_command(label='Plan süresi',command=lambda:duration(studio))

def duration(editor):
    if not editor.path or not editor.shot:return
    editor.stop()
    other=editor.scene.duration-editor.shot['duration']
    value=simpledialog.askfloat('Plan süresi',f'Saniye girin. Kalan bütçe {300-other:.2f} sn.\nÖnerilen toplam süre 60 sn.',initialvalue=editor.shot['duration'],minvalue=.01,maxvalue=round(300-other,8),parent=editor.root)
    if value is None:return
    value=round(value,6)
    if any(layer['end']>value for a in editor.shot['actors'] for layer in a.get('layers',[])):
        messagebox.showerror('Süre','Önce planı aşan hareket katmanlarını kısaltın.')
        return
    editor.shot['duration']=value
    start=0.;editor.scene.shots=[];editor.scene.samples=[]
    for i,shot in enumerate(editor.scene.data['shots']):
        editor.scene.shots.append((start,shot))
        editor.scene.samples.extend(start+shot['duration']*k for k in (.28,.72))
        editor.listing.delete(i)
        editor.listing.insert(i,f"  {i+1:02}    {start:05.2f}     {shot.get('title',shot['set'])}")
        if shot is editor.shot:current=start
        start+=shot['duration']
    editor.scene.duration=start
    editor.time.configure(to=max(0.,start-.01))
    editor.time.set(current+min(value/2,.2))
    editor.dirty=True
    editor.shot=None
    editor.preview()
    editor.status.configure(text='60 sn üzeri uzun proje' if start>60 else 'Plan süresi değişti.')

def audio_path(root):
    return filedialog.askopenfilename(parent=root,title='ElevenLabs konuşma dosyasını seçin',
              filetypes=[('Ses','*.mp3 *.wav *.m4a *.flac *.ogg *.aac')])

def attach(editor):
    from pyreels.lipsync import generate_lipsync
    if not editor.path or editor.who.current()<0:
        messagebox.showinfo('Ses','Önce bir oyuncu seçin.')
        return
    editor.stop()
    src=audio_path(editor.root)
    if not src:return
    try:
        track=generate_lipsync(src,fps=60)
        scene=editor.scene
        if track.duration_s>300:raise ValueError('En fazla 300 saniyelik bir kayıt seçin.')
        name=editor.shot['actors'][editor.who.current()]['id']
        note=f'{name} ile eşleştirilecek. Kayıt proje başından itibaren çalar.\nMevcut miks ve konuşma aralıkları bu kopyada kaldırılır.'
        if track.duration_s>scene.duration:note+='\nKayıt proje süresini aşıyor. Sonu kesilecek.'
        if not messagebox.askokcancel('Ses bağla',note,parent=editor.root):return
        key=audio_copy(src,scene.root)
        scene.data.update(speaker=name,voice=key,lip_sync=True)
        for k in ('audio','transcript'):scene.data.pop(k,None)
        for _,shot in scene.shots:
            shot.pop('speaker',None)
            for a in [*shot['actors'],*shot.get('assets',[])]:
                a.pop('speak',None);a.pop('speech',None)
        scene.voice=scene.visemes=track
        scene.audio=scene.root/key
        editor.sound.reset()
        editor.dirty=True
        editor.preview()
        editor.status.configure(text=f'{name}   /   {track.duration_s:.2f} sn')
    except Exception as e:messagebox.showerror('Ses yüklenemedi',str(e))

def designer(editor,new=False):
    editor.stop()
    if not new and (not editor.path or editor.who.current()<0):
        messagebox.showinfo('Karakter','Önce bir oyuncu seçin.')
        return
    if new and editor.dirty:
        editor.save()
        if editor.dirty:return
    win=tk.Toplevel(editor.root)
    win.title('Sesten yeni proje' if new else 'Karakter tasarla')
    win.transient(editor.root);win.grab_set()
    panel=ttk.Frame(win,padding=18);panel.pack()
    ttk.Label(panel,text='ElevenLabs  /  Otomatik dudak senkronu' if new else 'Yüz, yaş ve kumaş',font=('Segoe UI',13,'bold')).pack(anchor='w',pady=7)
    person=ttk.Combobox(panel,values=NAMES,state='readonly',width=33);person.pack(fill='x')
    age=tk.IntVar(value=28)
    fabric=ttk.Combobox(panel,values=FABRICS,state='readonly')
    builds=('average','slim','athletic','heavy')
    beards=('auto','none','stubble','short','full')
    build=ttk.Combobox(panel,values=('Normal','İnce','Atletik','İri'),state='readonly')
    beard=ttk.Combobox(panel,values=('Yaşa göre','Sakalsız','Kirli sakal','Kısa','Dolgun'),state='readonly')
    wrinkles=tk.IntVar(value=-1)
    def change(*args):
        build.current(0);beard.current(0);wrinkles.set(-1)
        age.set(MODELS[PEOPLE[person.current()]][0])
        fabric.set(MODELS[PEOPLE[person.current()]][3])
    person.bind('<<ComboboxSelected>>',change);person.current(0);change()
    if not new:
        tk.Scale(panel,from_=0,to=110,variable=age,orient='horizontal',label='Yaş').pack(fill='x')
        ttk.Label(panel,text='Kumaş').pack(anchor='w',pady=6)
        fabric.pack(fill='x')
        for title,box in [('Vücut ve kıyafet kesimi',build),('Sakal · 18 yaş ve üzeri',beard)]:
            ttk.Label(panel,text=title).pack(anchor='w',pady=5)
            box.pack(fill='x')
        tk.Scale(panel,from_=-1,to=100,variable=wrinkles,orient='horizontal',label='Kırışıklık %  (−1 otomatik)').pack(fill='x')
        active=editor.shot['actors'][editor.who.current()]
        original=active.get('character',{})
        if isinstance(original,dict):
            key=original.get('preset',active.get('costume'))
            if key in PEOPLE:
                person.current(PEOPLE.index(key));change()
                old=active['_spec']
                age.set(int(old.age));fabric.set(old.fabric)
                build.current(builds.index(old.build) if old.build in builds else 0)
                beard.current(beards.index(old.beard))
                wrinkles.set(-1 if old.wrinkles is None else round(old.wrinkles*100))
    else:
        ttk.Label(panel,text='Sesin uzunluğu proje süresini belirler.\nÖnerilen 60 sn, en fazla 300 sn.').pack(anchor='w',pady=12)
    def commit():
        model=PEOPLE[person.current()]
        if new:
            src=audio_path(win)
            if not src:return
            dst=filedialog.asksaveasfilename(parent=win,title='Yeni proje',defaultextension='.json',filetypes=[('JSON','*.json')])
            if not dst:return
            try:info=voice_project(src,dst,model)
            except Exception as e:
                messagebox.showerror('Ses yüklenemedi',str(e),parent=win)
                return
            win.destroy();editor.load(Path(dst))
            editor.status.configure(text='60 sn üzeri uzun proje' if info['warnings'] else 'Ses ve dudaklar eşlendi.')
        else:
            before=deepcopy(active)
            for k in ('hair','haircut','costume','glasses'):active.pop(k,None)
            overrides=dict(preset=model,age=age.get(),fabric=fabric.get(),build=builds[build.current()],
                           beard=beards[beard.current()],wrinkles=None if wrinkles.get()<0 else wrinkles.get()/100)
            active['character']={**(original if isinstance(original,dict) and original.get('preset')==model else {}),**overrides}
            spec=build_character(active)
            active.update(_spec=spec,_style=spec.costume)
            editor.history.record(active,before,'Character')
            editor.dirty=True
            win.destroy();editor.sync();editor.preview()
    ttk.Button(panel,text='Ses seç ve proje oluştur' if new else 'Modeli uygula',command=commit).pack(fill='x',pady=15)

class Sound:
    """Windows waveaudio playback, with seek in milliseconds and no external player."""
    def __init__(self):
        self.current=None;self.temp=None
        self.alias='pyreels'+str(id(self))
    def command(self,c):
        import ctypes
        return ctypes.windll.winmm.mciSendStringW(c,None,0,None)
    def reset(self):
        if self.temp:
            self.command('close '+self.alias)
            self.temp.cleanup();self.temp=None
        self.current=None
    def stop(self):
        if self.current:self.command('stop '+self.alias)
    def start(self,path,start,end):
        import os,subprocess,tempfile,imageio_ffmpeg
        if os.name!='nt' or not path:return
        if self.current!=path:
            self.reset()
            self.temp=tempfile.TemporaryDirectory()
            wav=Path(self.temp.name)/'play.wav'
            subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-nostdin','-v','error','-i',str(path),'-ar','44100','-ac','2','-t','300',str(wav)],check=True,creationflags=subprocess.CREATE_NO_WINDOW)
            if self.command(f'open "{wav}" type waveaudio alias {self.alias}'):raise RuntimeError('Ses aygıtı açılamadı.')
            self.current=path
        import wave
        with wave.open(str(Path(self.temp.name)/'play.wav')) as f:stop=min(end,f.getnframes()/f.getframerate())
        if start<stop:self.command(f'play {self.alias} from {int(start*1000)} to {int(stop*1000)}')
