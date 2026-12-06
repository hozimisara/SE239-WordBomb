import socket
import threading
import queue
import time
import tkinter as tk
from tkinter import messagebox
import sys
import subprocess
from pathlib import Path
import math
import random

HOST = '127.0.0.1'
PORT = 5050
BLUE = '#0879DB'
ORANGE = '#FF4515'
YELLOW = '#FFDA19'
BLACK = '#171717'

class Client:
    def __init__(self, root):
        self.root = root
        root.title('WORD BOMB')
        root.geometry('720x740')
        root.resizable(False, False)
        root.minsize(600, 690)
        root.configure(bg=BLUE)
        self.client = None
        self.inbox = queue.Queue()
        self.turn = 0
        self.deadline = 0
        self.name = ''
        self.lives = {}
        self.active = ""
        self.countdown_audio = None
        self.used = []
        self.status_window = None
        self.fx_job = None      # running explosion animation (after id)
        self.shake = (0, 0)     # current screen-shake offset
        self.embers = []        # fuse trail particles (see set_bar)
        self.can_replay = False
        self.welcome()
        root.protocol('WM_DELETE_WINDOW', self.close)
        root.after(50, self.poll)

    def clear(self):
        if self.fx_job:                    # stop an explosion before its canvas is destroyed
            self.root.after_cancel(self.fx_job)
            self.fx_job = None
        self.shake = (0, 0)
        self.embers = []
        for widget in self.root.winfo_children():
            widget.destroy()

    def panel(self, c, x, y, w, h, color):
        c.create_rectangle(x+5,y+5,x+w+5,y+h+5,fill=BLACK,outline='')
        return c.create_rectangle(x,y,x+w,y+h,fill=color,outline=BLACK,width=3)

    def button(self, c, x, y, w, h, text, command, color=YELLOW):
        frame = tk.Frame(c, bg=BLACK, padx=3, pady=3)
        button = tk.Label(frame, text=text, bg=color, fg=BLACK,
                          font=('Helvetica',15,'bold'), cursor='hand2')
        button.pack(fill='both',expand=True)
        c.create_rectangle(x+5,y+5,x+w+5,y+h+5,fill=BLACK,outline='')
        c.create_window(x,y,window=frame,width=w,height=h,anchor='nw')
        button.bind('<Button-1>', lambda e: command())
        button.bind('<Enter>', lambda e: button.config(bg='#FFFFFF'))
        button.bind('<Leave>', lambda e: button.config(bg=color))
        return button

    def field(self, c, x, y, w, h, value=''):
        self.panel(c,x,y,w,h,'#FFF5DA')
        entry = tk.Entry(c,font=('Helvetica',17,'bold'),bg='#FFF5DA',fg=BLACK,
                         insertbackground=BLACK,relief='flat',highlightthickness=0,
                         disabledbackground='#FFF5DA',disabledforeground='#777777')
        entry.insert(0,value)
        c.create_window(x+8,y+5,window=entry,width=w-16,height=h-10,anchor='nw')
        return entry

    def stop_countdown(self):
        if self.countdown_audio is not None:
            if self.countdown_audio.poll() is None:
                self.countdown_audio.terminate()
            self.countdown_audio = None

    def sound(self, name):
        # macOS plays short original sound effects without extra packages.
        if sys.platform == 'darwin':
            try:
                player = subprocess.Popen(['afplay',str(Path(__file__).with_name('sounds') / (name+'.wav'))],
                                          stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                if name == 'countdown':
                    self.countdown_audio = player
            except OSError:
                pass
        elif name != 'countdown':
            self.root.bell()

    def burst(self, canvas, x, y, outer, inner, color):
        points = []
        for i in range(24):
            angle = i * math.pi / 12
            radius = outer if i % 2 == 0 else inner
            points.extend((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        canvas.create_polygon(points, fill=color, outline=BLACK, width=3)

    def mascot(self, c, x, y, r, prompt=None):
        c.create_line(x, y-r, x-8, y-r-38, x+42, y-r-48, smooth=True, fill=BLACK, width=14)
        c.create_line(x, y-r, x-8, y-r-38, x+42, y-r-48, smooth=True, fill='#EAB45C', width=8)
        for i in range(4):
            c.create_line(x+5+i*8,y-r-35-i*3,x+10+i*8,y-r-27-i*3,fill=BLACK,width=2)
        self.burst(c,x+45,y-r-48,29,13,YELLOW)
        self.burst(c,x+45,y-r-48,14,6,'#FFF5DA')
        for dx,dy in [(38,-38),(65,-20),(-30,-20)]:
            c.create_line(x+45+dx*.65,y-r-48+dy*.65,x+45+dx,y-r-48+dy,fill=YELLOW,width=4)
        c.create_oval(x-r-4,y-r-4,x+r+4,y+r+4,fill=BLACK,outline='#FFF5DA',width=5)
        c.create_oval(x-r+5,y-r+5,x+r-5,y+r-5,fill='#25252B',outline='')
        c.create_rectangle(x-r*.23,y-r-10,x+r*.23,y-r+8,fill='#25252B',outline=BLACK,width=4)
        c.create_arc(x-r*.78,y-r*.78,x+r*.78,y+r*.78,start=105,extent=45,style='arc',outline='#FFF5DA',width=6)
        for i in range(4):
            c.create_oval(x-r*.7+i*5,y+r*.45+i*3,x-r*.7+i*5+4,y+r*.45+i*3+4,fill=BLACK,outline='')
        for side in (-1,1):
            for offset in (9,19):
                xx=x+side*(r+offset)
                c.create_arc(xx-15,y-30,xx+15,y+30,start=100 if side<0 else -80,extent=150,style='arc',outline=BLACK,width=3)
        scale=.45 if prompt is not None else 1
        for dx,dy in [(-.24,.02),(.25,-.14)]:
            ex=x+dx*r; ey=y+dy*r-(r*.36 if prompt is not None else 0)
            w=r*.28*scale; h=r*.37*scale
            c.create_oval(ex-w,ey-h,ex+w,ey+h,fill='#FFF5DA',outline=BLACK,width=2)
            c.create_oval(ex,ey-h*.7,ex+w*.75,ey+h*.5,fill=BLACK,outline='')
        if prompt is not None:
            return c.create_text(x,y+r*.34,text=prompt,fill='#FFF5DA',font=('Helvetica',32,'bold'))

    def banner(self, height=290):
        c=tk.Canvas(self.root,width=720,height=height,bg=ORANGE,highlightthickness=0)
        c.pack(fill='x')
        for points in [(0,0,150,0,360,height/2,0,height*.36),(720,0,570,0,360,height/2,720,height*.36),(0,height,150,height,360,height/2,0,height*.7),(720,height,570,height,360,height/2,720,height*.7)]:
            c.create_polygon(points,fill=BLUE,outline=BLACK,width=2)
        for points in [(210,0,330,0,360,height/2),(0,height*.43,0,height*.65,360,height/2),(720,height*.43,720,height*.65,360,height/2),(250,height,430,height,360,height/2)]:
            c.create_polygon(points,fill=YELLOW,outline='')
        for x in range(8,720,13):
            for y in range(8,height,13):
                if (x<155 or x>565) and (y//13)%2 == 0:
                    c.create_oval(x,y,x+3,y+3,fill='#233C68',outline='')
        return c

    def welcome(self):
        self.client = None
        self.clear()
        c=self.banner(740)
        for x,y,letter in [(55,100,'W'),(615,75,'A'),(65,355,'B'),(610,355,'R'),(90,570,'O'),(600,610,'D')]:
            self.panel(c,x,y,55,55,'#FFF5DA')
            c.create_text(x+27,y+27,text=letter,font=('Helvetica',29,'bold'),fill=BLACK)
        self.mascot(c,360,135,77)
        for text,y,size,color in [('WORD',260,76,'#FFF5DA'),('BOMB!',340,83,YELLOW)]:
            for dx,dy in [(-2,0),(2,0),(0,-2),(0,2),(5,6)]:
                c.create_text(360+dx,y+dy,text=text,font=('Helvetica',size,'bold italic'),fill=BLACK)
            c.create_text(360,y,text=text,font=('Helvetica',size,'bold italic'),fill=color)
        self.panel(c,185,395,350,34,'#FFF5DA')
        c.create_text(360,412,text='THINK FAST. TYPE FASTER.',font=('Helvetica',15,'bold'),fill=BLACK)
        c.create_text(360,451,text='YOUR USERNAME',font=('Helvetica',12,'bold'),fill=BLACK)
        self.username=self.field(c,190,465,340,43)
        c.create_text(360,528,text='SERVER IP  /  SAME MAC: 127.0.0.1',font=('Helvetica',11,'bold'),fill=BLACK)
        self.host=self.field(c,190,540,340,38,HOST)
        self.button(c,190,590,340,44,"LET'S PLAY!  ▶",self.connect)
        self.button(c,190,646,340,40,'HOW TO PLAY',lambda: messagebox.showinfo('Rules','Type a real word containing the prompt within 10 seconds. No repeats. Three lives each!'),'#FFF5DA')
        c.create_text(360,710,text='2 PLAYERS  ★  3 LIVES  ★  10 SECONDS',font=('Helvetica',13,'bold'),fill=BLACK)
        self.username.bind('<Return>',lambda e:self.connect())
        self.username.focus_set()

    def connect(self):
        name = self.username.get().strip()
        if not name or not all(c.isalnum() or c == '_' for c in name) or len(name) > 24:
            messagebox.showerror('Username', 'Use 1–24 letters, numbers or underscores.')
            return
        try:
            self.client = socket.create_connection((self.host.get().strip(), PORT), timeout=3)
            self.client.settimeout(None)
            self.name = name
            self.used = []
            self.can_replay = False
            self.send('JOIN|' + name)
            threading.Thread(target=self.receive_messages, args=(self.client,), daemon=True).start()
            self.play_screen()
        except OSError as error:
            messagebox.showerror('Connection', str(error))

    def send(self, message):
        try:
            self.client.sendall((message + '\n').encode('utf-8'))
        except (OSError, AttributeError):
            self.inbox.put((self.client, 'DISCONNECTED'))

    def receive_messages(self, sock):
        # Background thread: Tkinter must only be touched by the main thread,
        # so received lines go into a queue that poll() empties every 50 ms.
        # Each item remembers its socket, so lines from an old connection
        # (e.g. after a rejected username) are ignored.
        try:
            with sock.makefile('r', encoding='utf-8') as reader:
                for line in reader:
                    self.inbox.put((sock, line.strip()))
        except OSError:
            pass
        finally:
            self.inbox.put((sock, 'DISCONNECTED'))

    def back_to_login(self, error):
        # Username was rejected: close this connection and show the login screen again.
        try:
            self.client.close()
        except OSError:
            pass
        self.welcome()
        messagebox.showerror('Username', error)

    def play_screen(self):
        self.clear()
        c=self.banner(740)
        self.canvas=c
        self.panel(c,20,15,680,45,'#FFF5DA')
        c.create_text(360,37,text='WORD BOMB!  /  ARCADE DUEL',font=('Helvetica',23,'bold italic'),fill=BLACK)
        self.cards=[]
        self.names=[]
        self.hearts=[]
        for x in (25,405):
            self.cards.append(self.panel(c,x,78,290,80,'#FFF5DA'))
            self.names.append(c.create_text(x+145,98,text='WAITING...',font=('Helvetica',16,'bold'),fill=BLACK))
            self.hearts.append(c.create_text(x+145,132,text='♥ ♥ ♥',font=('Helvetica',24,'bold'),fill=ORANGE))
        c.create_text(360,118,text='VS.',font=('Helvetica',25,'bold italic'),fill=BLACK)
        self.panel(c,25,176,670,294,BLUE)
        self.burst(c,360,326,123,83,YELLOW)
        self.prompt=self.mascot(c,360,330,65,'?')
        self.panel(c,215,185,290,35,'#FFF5DA')
        self.status=c.create_text(360,202,text='CONNECTING...',font=('Helvetica',16,'bold italic'),fill=BLACK)
        self.clock=c.create_text(360,421,text='WAITING FOR MATCH',font=('Helvetica',16,'bold'),fill='white')
        c.create_rectangle(130,440,590,458,fill='#FFF5DA',outline=BLACK,width=3)
        # The timer is drawn as a burning fuse: the rope gets shorter as time
        # runs out, a spark burns at its tip and leaves a charred trail.
        self.fuse_x0, self.fuse_x1, self.fuse_y = 138, 582, 449
        self.charred=c.create_line(self.fuse_x0,self.fuse_y,self.fuse_x1,self.fuse_y,fill='#5A4A3A',width=3,dash=(3,4))
        self.rope=c.create_line(self.fuse_x0,self.fuse_y,self.fuse_x1,self.fuse_y,fill='#EAB45C',width=7,capstyle='round')
        self.rope_twist=c.create_line(self.fuse_x0,self.fuse_y,self.fuse_x1,self.fuse_y,fill='#9C6B2F',width=7,dash=(2,6))
        self.embers=[]          # [item, vx, vy, frames_left] trail particles
        self.fizzled=True       # True once the spark reached the end of the fuse
        self.panel(c,25,483,670,45,'#FFF5DA')
        self.feedback=c.create_text(360,505,text='Get ready!',font=('Helvetica',14,'bold'),fill=BLACK,width=640)
        self.entry=self.field(c,25,541,430,48)
        self.entry.bind('<Return>',lambda e:self.submit())
        self.submit_button=self.button(c,470,541,225,48,'PASS THE BOMB!',self.submit)
        self.panel(c,25,604,670,62,'#FFF5DA')
        c.create_text(40,615,text='USED WORDS',anchor='nw',font=('Helvetica',11,'bold'),fill=BLACK)
        self.words_display=c.create_text(40,639,text='No words yet.',anchor='nw',width=640,font=('Helvetica',12,'bold'),fill=BLACK)
        self.button(c,25,680,210,40,'PLAYER STATUS',lambda:self.send('LIST'),'#FFF5DA')
        self.replay_button=self.button(c,255,680,210,40,'PLAY AGAIN',self.play_again,'#FFF5DA')
        self.replay_button.config(fg='#777777')
        self.button(c,485,680,210,40,'DISCONNECT',self.close,'#FFF5DA')
        self.enable(False)

    def note(self, text):
        self.canvas.itemconfig(self.feedback,text=text)

    def enable(self, allowed):
        self.entry.config(state='normal' if allowed else 'disabled')
        self.submit_button.config(fg=BLACK if allowed else '#777777')
        if allowed:
            self.entry.focus_set()

    def set_status(self,text):
        self.canvas.itemconfig(self.status,text=text.upper())

    def set_clock(self,text):
        self.canvas.itemconfig(self.clock,text=text)

    def set_bar(self,value):
        """Draw the fuse for `value` seconds left (10 = full rope, 0 = burnt)."""
        c = self.canvas
        ox, oy = self.shake                       # keep in place during screen shake
        x0, x1, y = self.fuse_x0+ox, self.fuse_x1+ox, self.fuse_y+oy
        tip = x0 + (x1 - x0) * max(0, min(value, 10)) / 10
        c.coords(self.rope, x0, y, max(tip, x0+0.1), y)
        c.coords(self.rope_twist, x0, y, max(tip, x0+0.1), y)
        c.coords(self.charred, tip, y, x1, y)
        c.delete('spark')
        if value > 0 and self.deadline:
            self.fizzled = False
            urgent = value <= 3
            # flickering spark at the burning tip, bigger and redder when urgent
            size = random.uniform(10, 15) * (1.5 if urgent else 1)
            self.spark_burst(tip, y, size, ORANGE if urgent else YELLOW)
            self.spark_burst(tip, y, size*0.45, '#FFF5DA')
            for _ in range(3 if urgent else 2):   # embers and smoke trail behind
                self.add_ember(tip, y, random.uniform(-1, 3), random.uniform(-4, -1),
                               random.choice([YELLOW, ORANGE, '#FFF5DA', '#555555']))
        elif not self.fizzled and self.deadline:
            # the spark reached the end: a shower of sparks, the bomb blows up
            # when the server's BOOM arrives
            self.fizzled = True
            for _ in range(25):
                a = random.uniform(0, 2*math.pi); v = random.uniform(3, 9)
                self.add_ember(tip, y, math.cos(a)*v, math.sin(a)*v-3, random.choice([YELLOW, ORANGE, BLACK]))
        self.move_embers()

    def spark_burst(self, x, y, size, color):
        points = []
        for i in range(16):
            r = size if i % 2 == 0 else size * random.uniform(0.3, 0.5)
            a = i * math.pi / 8 + random.uniform(-0.15, 0.15)
            points.extend((x + r*math.cos(a), y + r*math.sin(a)))
        self.canvas.create_polygon(points, fill=color, outline=BLACK, width=1, tags='spark')

    def add_ember(self, x, y, vx, vy, color):
        r = random.uniform(1.5, 3.5)
        item = self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=color, outline='', tags='ember')
        self.embers.append([item, vx, vy, random.randint(6, 14)])

    def move_embers(self):
        # embers drift, fall with gravity and disappear after a few frames
        alive = []
        for ember in self.embers:
            item, vx, vy, life = ember
            if life <= 0:
                self.canvas.delete(item)
                continue
            self.canvas.move(item, vx, vy)
            ember[2] = vy + 0.6
            ember[3] = life - 1
            alive.append(ember)
        self.embers = alive

    def submit(self):
        word = self.entry.get().strip()
        if word and str(self.entry.cget('state')) == 'normal':
            self.send(f'WORD|{self.turn}|{word}')
            self.entry.delete(0, 'end')

    # ---------------------------------------------------------- explosion effect
    def explode(self, word, big=False):
        """Animated bomb explosion over the bomb: fireball, shockwave rings,
        flying sparks, a comic word and screen shake. Runs with root.after,
        so the GUI never freezes. All shapes have the tag 'fx'."""
        c = self.canvas
        self.stop_explosion()
        x, y = 360, 330
        size = 1.4 if big else 1.0
        sparks = []
        for _ in range(28 if big else 18):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(6, 14) * size
            color = random.choice([YELLOW, ORANGE, '#FFF5DA', BLACK])
            r = random.uniform(4, 8)
            item = c.create_oval(x-r, y-r, x+r, y+r, fill=color, outline='', tags='fx')
            sparks.append((item, math.cos(angle) * speed, math.sin(angle) * speed))
        frames = 22 if big else 18
        # Explosion style: a full-size layered burst (black outline, orange,
        # yellow centre) inside an orange and a yellow shockwave ring. It grows
        # in quickly, holds while pulsing, then disappears.

        def frame(i):
            c.delete('fxframe')   # redraw the burst and text every frame
            t = i / frames
            grow = min(1, (i + 1) / 4)                 # full size after 4 frames
            pulse = 1 + 0.05 * math.sin(i * 1.3)       # slight throb while held
            # fireball: three spiky bursts on top of each other
            for scale, color in ((1.0, BLACK), (0.82, ORANGE), (0.5, YELLOW)):
                outer = 108 * size * scale * grow * pulse
                self.burst_fx(x, y, outer, outer * 0.6, color, i)
            # shockwave rings: grow to just outside the burst and stay
            for k, (radius, color) in enumerate(((132, ORANGE), (112, YELLOW))):
                rr = radius * size * min(1, (i + 1) / 6)
                c.create_oval(x-rr, y-rr, x+rr, y+rr, outline=color,
                              width=4 if k == 0 else 3, tags=('fx', 'fxframe'))
            # comic word, slightly bouncing
            font = int((34 + 22 * grow) * size)
            for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3), (6, 6)):
                c.create_text(x+dx, y+dy, text=word, fill=BLACK,
                              font=('Helvetica', font, 'bold italic'), tags=('fx', 'fxframe'))
            c.create_text(x, y, text=word, fill='#FFF5DA' if big else YELLOW,
                          font=('Helvetica', font, 'bold italic'), tags=('fx', 'fxframe'))
            # sparks fly outward and fall (gravity)
            for item, vx, vy in sparks:
                c.move(item, vx, vy + i * 0.8)
            c.tag_raise('fx')
            # screen shake
            power = (12 if big else 7) * (1 - t)
            self.set_shake(random.uniform(-power, power), random.uniform(-power, power))
            if i < frames:
                self.fx_job = self.root.after(30, frame, i + 1)
            else:
                self.stop_explosion()

        frame(0)

    def burst_fx(self, x, y, outer, inner, color, spin):
        points = []
        for i in range(24):
            angle = i * math.pi / 12 + spin * 0.05
            radius = outer if i % 2 == 0 else inner
            points.extend((x + radius * math.cos(angle), y + radius * math.sin(angle)))
        self.canvas.create_polygon(points, fill=color, outline=BLACK, width=3, tags=('fx', 'fxframe'))

    def set_shake(self, dx, dy):
        # move every canvas item by the difference from the last offset
        ox, oy = self.shake
        self.canvas.move('all', dx - ox, dy - oy)
        self.shake = (dx, dy)

    def stop_explosion(self):
        if self.fx_job:
            self.root.after_cancel(self.fx_job)
            self.fx_job = None
        try:
            self.set_shake(0, 0)
            self.canvas.delete('fx')
        except tk.TclError:
            pass   # screen already destroyed

    def flash_entry(self):
        # the text box blinks red three times
        def blink(n):
            try:
                self.entry.config(bg='#FF8A70' if n % 2 == 0 else '#FFF5DA')
                if n < 5:
                    self.root.after(90, blink, n + 1)
            except tk.TclError:
                pass
        blink(0)

    def play_again(self):
        # Only allowed after a match ended; server puts us back in the queue.
        if self.can_replay:
            self.can_replay = False
            self.replay_button.config(fg='#777777')
            self.send('READY')

    def show_status(self, fields):
        # Non-modal window so the game keeps running while it is open.
        lines = []
        for field in fields:
            key, _, value = field.partition('=')
            label = {'waiting': 'Waiting', 'finished': 'Finished'}.get(key, 'Match ' + key[1:])
            lines.append(f'{label}: {value.replace(",", ", ") or "-"}')
        text = '\n'.join(lines)
        if self.status_window is None or not self.status_window.winfo_exists():
            self.status_window = tk.Toplevel(self.root, bg='#FFF5DA', padx=20, pady=15)
            self.status_window.title('Player status')
            self.status_label = tk.Label(self.status_window, bg='#FFF5DA', fg=BLACK, justify='left',
                                         font=('Helvetica', 14, 'bold'))
            self.status_label.pack()
            tk.Button(self.status_window, text='Refresh', command=lambda: self.send('LIST')).pack(pady=(10, 0))
        self.status_label.config(text=text)
        self.status_window.lift()

    def update_score(self):
        for i,(name,lives) in enumerate(self.lives.items()):
            self.canvas.itemconfig(self.names[i],text=name.upper())
            self.canvas.itemconfig(self.hearts[i],text='♥ '*lives+'♡ '*(3-lives))
            self.canvas.itemconfig(self.cards[i],fill=YELLOW if name==self.active else '#FFF5DA')

    def handle(self, message):
        p = message.split('|')
        kind = p[0]
        if kind == 'WELCOME':
            self.note('Welcome, ' + p[1] + '!')
        elif kind == 'MATCH':
            self.lives = {p[2]: int(p[4]), p[3]: int(p[4])}
            self.used = []
            self.canvas.itemconfig(self.words_display, text='No words yet.')
            self.note('Match ' + p[1] + ': ' + p[2] + ' vs ' + p[3])
            self.update_score()
        elif kind == 'TURN':
            self.turn = int(p[1])
            self.active = p[2]
            self.stop_countdown()
            self.update_score()
            self.deadline = time.monotonic() + int(p[4])
            self.sound('countdown')
            self.canvas.itemconfig(self.prompt, text=p[3])
            self.set_status('YOUR TURN!' if p[2] == self.name else p[2] + "'s turn")
            self.enable(p[2] == self.name)
        elif kind == 'VALID':
            self.stop_countdown()
            self.deadline = 0
            self.sound('valid')
            self.used.append(p[2].upper())
            self.canvas.itemconfig(self.words_display,text='  •  '.join(self.used[-8:]))
            self.note(p[1] + ' played ' + p[2].upper() + ' — accepted!')
        elif kind == 'BOOM':
            self.stop_countdown()
            self.deadline = 0
            self.lives[p[1]] = int(p[2])
            self.update_score()
            self.note('BOOM! ' + p[1] + ' lost a life.')
            self.sound('boom')
            self.explode('BOOM!', big=True)
        elif kind == 'WIN':
            self.stop_countdown()
            self.deadline = 0
            self.deadline = 0
            self.set_bar(0)
            self.set_clock('Round ended')
            self.enable(False)
            self.set_status('YOU WIN!' if p[1] == self.name else 'GAME OVER')
            self.canvas.itemconfig(self.prompt, text='WIN!' if p[1] == self.name else 'END')
            self.note('Winner: ' + p[1] + ' (' + p[2] + ')  —  press PLAY AGAIN for a new match')
            self.can_replay = True
            self.replay_button.config(fg=BLACK)
        elif kind == 'STATUS':
            self.show_status(p[1:])
        elif kind == 'ERROR' and p[1] == 'NAME_TAKEN':
            self.back_to_login('That username is already online. Pick another one.')
        elif kind == 'ERROR' and p[1] == 'BAD_NAME':
            self.back_to_login('Use 1–24 letters, numbers or underscores.')
        elif kind == 'WAITING':
            self.stop_countdown()
            self.deadline = 0
            self.set_status('Finding opponent...')
            self.set_clock('WAITING FOR MATCH')
            self.canvas.itemconfig(self.prompt, text='?')
        elif kind in ('DISCONNECTED', 'SHUTDOWN'):
            self.stop_countdown()
            self.deadline = 0
            self.set_bar(0)
            self.set_clock('Connection closed')
            self.enable(False)
            self.can_replay = False
            self.replay_button.config(fg='#777777')
            self.set_status('Server stopped' if kind == 'SHUTDOWN' else 'Server disconnected')
            self.note('Lost connection to the server. Close the window and reconnect.')
            if kind == 'SHUTDOWN':
                self.client.close()
                self.client = None   # ignore the DISCONNECTED that follows
        elif kind == 'INVALID':
            self.sound('error')
            self.explode(random.choice(['KABOOM!', 'BLAM!', 'POW!', 'WRONG!']))
            self.flash_entry()
            reasons = {'USED': 'That word was already used.', 'NOT_A_WORD': 'Try a real English word.', 'NO_PROMPT': 'Your word must contain the prompt.'}
            self.note(reasons.get(p[1], 'Try another word.'))
        elif kind == 'ERROR':
            reasons = {'NOT_YOUR_TURN': 'Wait for your turn.', 'LATE_WORD': 'Time ran out!', 'BAD_MESSAGE': 'Invalid request.',
                       'NOT_LOGGED_IN': 'Log in first.', 'ALREADY_PLAYING': 'You are already waiting or playing.'}
            self.note(reasons.get(p[1], 'Request rejected.'))

    def poll(self):
        while not self.inbox.empty():
            sock, message = self.inbox.get()
            if sock is self.client and self.client is not None:
                try:
                    self.handle(message)
                except (IndexError, ValueError):
                    pass   # ignore a malformed line from the server instead of crashing
        if not self.deadline and self.embers:
            self.move_embers()
        if self.deadline:
            remaining = max(0, self.deadline - time.monotonic())
            self.set_bar(remaining)
            self.set_clock(f'{remaining:.1f} SECONDS LEFT')
            if remaining == 0:
                self.stop_countdown()
        self.root.after(50, self.poll)

    def close(self):
        self.stop_countdown()
        if self.client:
            try:
                self.send('QUIT')
                self.client.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.client.close()
        self.root.destroy()

if __name__ == '__main__':
    root = tk.Tk()
    Client(root)
    root.mainloop()
