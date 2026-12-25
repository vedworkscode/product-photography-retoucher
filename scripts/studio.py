"""Local path editor. Run from the repository root."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import cv2 as cv
import numpy as np
from PIL import Image, ImageTk

from src.core.io import read
from processors.led_strip.ribbons import curve, propose, render


class Studio:
    def __init__(self, win):
        self.win=win
        win.title('LED Studio   /   Geometry proof')
        win.geometry('1160x820')
        win.minsize(920,660)
        self.folder=None
        self.state={}
        self.selected=0
        self.undo=[]
        self.stroke=[]
        self.drag=None
        self.mode=tk.StringVar(value='Edit')
        self.status=tk.StringVar(value='Open a project or a TIFF to begin.')
        self.refine=tk.DoubleVar(value=.55)
        self.preview=False
        self.busy=False
        bar=ttk.Frame(win,padding=10)
        bar.pack(fill='x')
        for title,fn in [('Open project',self.open),('New TIFF',self.new),('Propose',self.detect),
                         ('Clear paths',self.clear),('Undo',self.restore),('Save',self.save),('Proof',self.proof),('Export PSD',self.export)]:
            ttk.Button(bar,text=title,command=fn).pack(side='left',padx=3)
        ttk.Label(win,textvariable=self.status,padding=8).pack(side='bottom',fill='x')
        panel=ttk.Frame(win,padding=12,width=210)
        panel.pack(side='right',fill='y')
        ttk.Label(panel,text='PATHS   /   back to front').pack(anchor='w')
        self.list=tk.Listbox(panel,height=8,width=25,exportselection=False)
        self.list.pack(fill='x',pady=8)
        self.list.bind('<<ListboxSelect>>',self.choose)
        for name in ['Edit','Draw','On top']:
            ttk.Radiobutton(panel,text=name,value=name,variable=self.mode).pack(anchor='w')
        for title,fn in [('Bring forward',lambda:self.move(1)),('Send back',lambda:self.move(-1)),
                         ('Split depth at point',self.split),('Remove path',self.remove)]:
            ttk.Button(panel,text=title,command=fn).pack(fill='x',pady=2)
        ttk.Label(panel,text='Refinement').pack(anchor='w',pady=(12,1))
        ttk.Scale(panel,variable=self.refine,command=self.change).pack(fill='x')
        self.fields={}
        for key in ['width','height','aspect']:
            row=ttk.Frame(panel)
            row.pack(fill='x',pady=3)
            ttk.Label(row,text=key.title()).pack(side='left')
            entry=ttk.Entry(row,width=8)
            entry.pack(side='right')
            self.fields[key]=entry
        ttk.Button(panel,text='Apply proportions',command=self.apply).pack(fill='x')
        ttk.Label(panel,text='Drag a dot to adjust. Draw a rough centerline to add a ribbon. On top raises a whole path. Gold dots start a higher span. Proof shows geometry only.',wraplength=183,justify='left').pack(pady=12)
        self.canvas=tk.Canvas(win,bg='#181c22',highlightthickness=0)
        self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Button-1>',self.press)
        self.canvas.bind('<B1-Motion>',self.motion)
        self.canvas.bind('<ButtonRelease-1>',self.release)
        self.canvas.bind('<Configure>',lambda e:self.draw())
        self.win.bind('<Control-z>',lambda e:self.restore())
        self.win.bind('<Control-s>',lambda e:self.save())

    def open(self):
        f=filedialog.askopenfilename(initialdir='outputs/studio',filetypes=[('LED project','project.json')])
        if f:
            self.load(Path(f))

    def new(self):
        f=filedialog.askopenfilename(filetypes=[('RGB TIFF','*.tif *.tiff')])
        if not f:
            return
        folder=Path('outputs/studio')/time.strftime('job-%Y%m%d-%H%M%S')
        folder.mkdir(parents=True)
        p=folder/'project.json'
        p.write_text(json.dumps(dict(source=f,paths=[],refine=.55)))
        self.load(p)
        self.detect()

    def load(self,file):
        state=json.loads(file.read_text())
        raw,_=read(state['source'])
        self.image=Image.fromarray((raw*255+.5).astype('uint8'))
        self.image.thumbnail((1600,1400))
        self.folder=file.parent
        self.state=state
        self.refine.set(state['refine'])
        self.selected=0
        self.point=None
        self.undo=[]
        self.status.set(str(self.folder))
        self.refresh()

    def remember(self):
        self.undo=(self.undo+[copy.deepcopy(self.state)])[-40:]

    def restore(self):
        if self.undo:
            self.state=self.undo.pop()
            self.refine.set(self.state['refine'])
            self.refresh()

    def save(self):
        if self.folder:
            (self.folder/'project.json').write_text(json.dumps(self.state,indent=2))
            self.status.set('Saved  '+str(self.folder))

    def clear(self):
        if self.folder:
            self.remember()
            self.state['paths']=[]
            self.refresh()

    def detect(self):
        if self.folder:
            self.remember()
            self.state['paths']=propose(np.asarray(self.image))
            self.refresh()

    def refresh(self):
        self.preview=False
        self.point=None
        paths=self.state['paths']
        self.list.delete(0,'end')
        for i,p in enumerate(paths):
            self.list.insert('end',f'{i+1:02d}    {len(p["points"])} controls')
        self.selected=max(0,min(self.selected,len(paths)-1))
        if paths:
            self.list.selection_set(self.selected)
            for k,e in self.fields.items():
                e.delete(0,'end')
                e.insert(0,str(round(paths[self.selected][k],3)))
        self.draw()

    def choose(self,event):
        if self.list.curselection():
            self.selected=self.list.curselection()[0]
            self.refresh()

    def apply(self):
        if self.state.get('paths'):
            values={k:float(e.get()) for k,e in self.fields.items()}
            if not all(.02<=v<=200 for v in values.values()):
                raise ValueError('Enter positive proportions under 200.')
            self.remember()
            p=self.state['paths'][self.selected]
            if 'widths' in p:
                p['widths']=[v*values['width']/p['width'] for v in p['widths']]
            p.update(values)
            self.refresh()

    def move(self,step):
        if self.state.get('paths'):
            self.remember()
            paths=self.state['paths']
            k=max(0,min(len(paths)-1,self.selected+step))
            paths.insert(k,paths.pop(self.selected))
            self.selected=k
            self.refresh()

    def remove(self):
        if self.state.get('paths'):
            self.remember()
            self.state['paths'].pop(self.selected)
            self.refresh()

    def split(self):
        if self.folder and self.point is not None:
            path=self.state['paths'][self.selected]
            if 0<self.point<len(path['points'])-1:
                self.remember()
                path['splits']=sorted(set(path.get('splits',[]))^{self.point})
                self.refresh()

    def change(self,value):
        if self.folder:
            self.state['refine']=float(value)
            self.preview=False
            self.draw()

    def proof(self):
        if not self.folder:
            return
        if not self.state['paths']:
            f=self.folder/'quick.png'
            if not f.exists():
                self.status.set('Use Propose or Draw first.')
                return
            self.mock=Image.open(f)
        else:
            h=round(self.image.height*1100/self.image.width)
            top,body,_,sh,tone,_=render(self.state,(h,1100))
            im=(1-body[:,:,None])*np.array([25,30,38])+tone[:,:,None]*[255,185,160]
            im=im*(1-top[:,:,None])+top[:,:,None]*[255,246,222]
            self.mock=Image.fromarray((im*(1-sh[:,:,None]*.64)).clip(0,255).astype('uint8'))
        self.preview=not self.preview
        self.draw()

    def draw(self):
        if not self.folder:
            return
        c=self.canvas
        c.delete('all')
        image=self.mock if self.preview else self.image
        ratio=self.image.height/self.image.width
        W=max(1,min(c.winfo_width(),int(c.winfo_height()/ratio)))
        H=max(1,int(W*ratio))
        self.factor=W/640
        self.origin=np.array([(c.winfo_width()-W)//2,(c.winfo_height()-H)//2])
        self.bitmap=ImageTk.PhotoImage(image.resize((W,H)))
        c.create_image(*self.origin,image=self.bitmap,anchor='nw')
        if self.preview:
            return
        for i,path in enumerate(self.state['paths']):
            pts,off=curve(path,self.state['refine'])
            color='#00f4e4' if i==self.selected else '#ed6e50'
            for line in [pts+off,pts-off]:
                c.create_line(*(line*self.factor+self.origin).flatten(),fill=color,width=2)
            if i==self.selected:
                for j,(x,y) in enumerate(np.array(path['points'])*self.factor+self.origin):
                    c.create_oval(x-4,y-4,x+4,y+4,fill='#ffc348' if j in path.get('splits',[]) else 'white')

    def pos(self,event):
        return (([event.x,event.y]-self.origin)/self.factor).tolist()

    def press(self,event):
        if not self.folder or self.preview:
            return
        pos=self.pos(event)
        if self.mode.get()=='Draw':
            self.stroke=[pos]
        elif self.state['paths']:
            paths=self.state['paths']
            if self.mode.get()=='On top':
                self.selected=min(range(len(paths)),key=lambda i:np.linalg.norm(curve(paths[i],self.refine.get())[0]-pos,axis=1).min())
                self.move(len(paths))
                return
            d=np.linalg.norm(np.array(paths[self.selected]['points'])-pos,axis=1)
            if d.min()<14:
                self.remember()
                self.drag=self.point=int(d.argmin())

    def motion(self,event):
        if self.stroke:
            self.stroke.append(self.pos(event))
            self.canvas.create_line(*(np.array(self.stroke[-2:])*self.factor+self.origin).flatten(),fill='#00ffee',width=3)
        elif self.drag is not None:
            pts=self.state['paths'][self.selected]['points']
            pos=self.pos(event)
            if any(np.linalg.norm(np.subtract(pos,p))<.2 for p in pts):
                return
            if self.drag in (0,len(pts)-1) and pts[0]==pts[-1]:
                pts[0]=pts[-1]=pos
            pts[self.drag]=pos
            self.draw()

    def release(self,event):
        self.drag=None
        if self.stroke:
            pts=cv.approxPolyDP(np.float32(self.stroke),2.5,False).reshape(-1,2).tolist()
            self.stroke=[]
            if len(pts)>=5 and np.linalg.norm(np.subtract(pts[0],pts[-1]))*self.factor<10:
                pts[-1]=pts[0]
            if len(pts)>1:
                self.remember()
                self.state['paths'].append(dict(points=pts,width=15,height=11,aspect=.55))
                self.selected=len(self.state['paths'])-1
            self.refresh()

    def export(self):
        if not self.folder or self.busy:
            return
        self.save()
        out=self.folder/time.strftime('export-%Y%m%d-%H%M%S')
        out.mkdir()
        (out/'project.json').write_text(json.dumps(self.state))
        self.busy=True
        self.queue=[[sys.executable,'-m','scripts.studio_render',str(out)],
                    [sys.executable,'scripts/photoshop.py',str(out)],
                    [sys.executable,'-m','src.validation.check',str(out)]]
        self.log=(out/'export.log').open('w')
        self.next_step(out)

    def next_step(self,out,proc=None):
        if proc is not None and proc.poll() is None:
            self.win.after(500,lambda:self.next_step(out,proc))
            return
        if proc is not None and proc.returncode or not self.queue:
            self.busy=False
            self.log.close()
            self.status.set(('Failed. Check export.log in ' if proc.returncode else 'Exported to ')+str(out))
            return
        args=self.queue.pop(0)
        self.status.set('Running '+args[-2])
        job=subprocess.Popen(args,stdout=self.log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
        self.next_step(out,job)


if __name__=='__main__':
    window=tk.Tk()
    window.report_callback_exception=lambda typ,err,tb:messagebox.showerror('LED Studio',str(err))
    studio=Studio(window)
    if len(sys.argv)>1:
        studio.load(Path(sys.argv[1]))
    window.mainloop()
