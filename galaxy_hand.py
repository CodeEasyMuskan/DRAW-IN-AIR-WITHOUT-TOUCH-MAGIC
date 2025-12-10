# galaxy_perfect_updated_full_fixed.py
# Air-draw magical galaxy with palm. Fast hand movement → more particles. Release to auto-fill shape.

import cv2
import mediapipe as mp
import pygame
import random
import math
import numpy as np
import sys
import pygame.gfxdraw

# ---------------- PYGAME SETUP ----------------
pygame.init()
WIDTH, HEIGHT = 1000, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Air Galaxy Draw - Perfect Full Fixed")
clock = pygame.time.Clock()
glow_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
trail_surface = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)

# ---------------- MEDIAPIPE HANDS ----------------
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=2,
                       min_detection_confidence=0.6,
                       min_tracking_confidence=0.6)
cap = cv2.VideoCapture(0)

# ---------------- PARTICLE SYSTEM ----------------
class Particle:
    def __init__(self, x, y, kind, color, speed_factor=0):
        self.x = float(x)
        self.y = float(y)
        self.kind = kind
        self.color = color
        self.life = random.randint(40,160) if kind!='spark' else random.randint(18,50)
        base_speed = {'dust': random.uniform(0.2,1.4),
                      'spark': random.uniform(1.2,3.2),
                      'trail': random.uniform(0.4,1.8)}[kind]
        angle = random.uniform(0,2*math.pi)
        self.vx = math.cos(angle) * (base_speed + speed_factor)
        self.vy = math.sin(angle) * (base_speed + speed_factor)
        if kind=='trail':
            self.vx *= 0.6
            self.vy *= 0.6
        self.size = random.uniform(1.0,3.2) if kind!='spark' else random.uniform(0.8,2.0)
        self.age = 0

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.995
        self.vy *= 0.995
        self.age += 1
        self.life -= 1
        return self.life>0 and 0<=self.x<WIDTH and 0<=self.y<HEIGHT

    def draw(self, surf):
        alpha = max(0,min(255,int(255*(self.life/max(1,(self.age+1))))))
        r,g,b = self.color.r, self.color.g, self.color.b
        s = max(1,int(self.size))
        if self.kind=='dust':
            pygame.gfxdraw.filled_circle(surf,int(self.x),int(self.y),s+2,(r,g,b,int(alpha*0.18)))
            pygame.gfxdraw.filled_circle(surf,int(self.x),int(self.y),s,(r,g,b,int(alpha*0.45)))
        elif self.kind=='spark':
            pygame.gfxdraw.filled_circle(surf,int(self.x),int(self.y),s,(r,g,b,min(255,alpha)))
        else:
            pygame.gfxdraw.filled_circle(surf,int(self.x),int(self.y),s+1,(r,g,b,int(alpha*0.35)))
            pygame.gfxdraw.filled_circle(surf,int(self.x),int(self.y),s,(r,g,b,int(alpha*0.7)))

particles = []

# ---------------- DRAWING ----------------
drawing = False
stroke = []
strokes_history = []

def clamp(val,minv,maxv): return max(minv,min(maxv,val))

def resample_path(path,N=200):
    if len(path)<2: return path[:]
    pts=np.array(path,dtype=float)
    d=np.sqrt(((pts[1:]-pts[:-1])**2).sum(axis=1))
    d=np.concatenate([[0.0],d])
    cum=d.cumsum()
    length=cum[-1]
    if length==0: return [tuple(pts[0])]*N
    xs=np.interp(np.linspace(0,length,N),cum,pts[:,0])
    ys=np.interp(np.linspace(0,length,N),cum,pts[:,1])
    return list(zip(xs,ys))

# ---------------- FILL SHAPE ----------------
def fill_shape_with_particles(path,intensity=3000):
    xs,ys=zip(*path)
    minx,maxx,miny,maxy=int(min(xs)),int(max(xs)),int(min(ys)),int(max(ys))
    pts_path=np.array(path)
    for _ in range(int(intensity/4)):
        x=random.randint(minx,maxx)
        y=random.randint(miny,maxy)
        if cv2.pointPolygonTest(pts_path,(x,y),False)>=0:
            kind=random.choices(['dust','trail','spark'],[0.5,0.35,0.15])[0]
            base_color=pygame.Color(0)
            h=clamp(random.uniform(220,300),0,360)
            s=clamp(random.uniform(60,95),0,100)
            v=clamp(random.uniform(70,100),0,100)
            base_color.hsva=(h,s,v,100)
            speed_factor = 0.5 if kind=='spark' else 0
            p=Particle(x+random.uniform(-4,4),y+random.uniform(-4,4),kind,base_color,speed_factor)
            particles.append(p)

def draw_soft_circle(surf,x,y,radius,color,alpha):
    pygame.gfxdraw.filled_circle(surf,int(x),int(y),int(radius),(int(color.r),int(color.g),int(color.b),int(alpha)))

# ---------------- MAIN LOOP ----------------
hue_cycle=260.0
last_pos=None

while True:
    for event in pygame.event.get():
        if event.type==pygame.QUIT:
            cap.release()
            pygame.quit()
            sys.exit()

    success,frame=cap.read()
    if not success: continue

    frame=cv2.flip(frame,1)
    img_rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
    results=hands.process(img_rgb)

    screen.fill((6,6,18))
    glow_surface.fill((0,0,0,0))
    trail_surface.fill((0,0,0,0))
    hue_cycle=(hue_cycle+0.8)%360

    if results.multi_hand_landmarks:
        for hand in results.multi_hand_landmarks:
            lm=hand.landmark
            px=int((lm[0].x+lm[9].x)/2*WIDTH)
            py=int((lm[0].y+lm[9].y)/2*HEIGHT)

            # ---------------- FAST PARTICLE SPAWN ----------------
            if last_pos is not None:
                dx=px-last_pos[0]
                dy=py-last_pos[1]
                speed=math.hypot(dx,dy)
                spawn_count=int(clamp(speed*8,8,50))  # faster hand → more particles
            else:
                speed=0
                spawn_count=8
            last_pos=(px,py)

            drawing=True
            stroke.append((px,py))
            base_color=pygame.Color(0)
            h=clamp(hue_cycle+random.uniform(-30,30),0,360)
            s=clamp(random.uniform(60,95),0,100)
            v=clamp(random.uniform(70,100),0,100)
            base_color.hsva=(h,s,v,100)

            for _ in range(spawn_count):
                kind=random.choices(['dust','trail','spark'],[0.5,0.35,0.15])[0]
                speed_factor = speed*0.08 if kind=='spark' else 0
                p=Particle(px+random.uniform(-4,4),py+random.uniform(-4,4),kind,base_color,speed_factor)
                particles.append(p)

            draw_soft_circle(glow_surface,px,py,30,base_color,32)
            draw_soft_circle(glow_surface,px,py,15,base_color,50)
            pygame.gfxdraw.filled_circle(glow_surface,px,py,5,(255,255,255,220))

    else:
        if drawing and len(stroke)>6:
            fill_shape_with_particles(stroke,intensity=3000)
            strokes_history.append(stroke[:])
        stroke=[]
        drawing=False
        last_pos=None

    # ---------------- UPDATE PARTICLES ----------------
    new_particles=[]
    for p in particles:
        if p.update():
            p.draw(glow_surface)
            new_particles.append(p)
    particles=new_particles

    # previous strokes faintly
    for s in strokes_history[-6:]:
        for (x,y) in resample_path(s,N=80):
            pygame.gfxdraw.aacircle(screen,int(x),int(y),1,(120,120,180,40))

    # static stars
    for _ in range(5):
        sx,sy=random.randint(0,WIDTH-1),random.randint(0,HEIGHT-1)
        pygame.gfxdraw.pixel(screen,sx,sy,(random.randint(120,255),random.randint(120,255),random.randint(180,255)))

    screen.blit(trail_surface,(0,0))
    screen.blit(glow_surface,(0,0))

    font=pygame.font.SysFont(None,20)
    help_text=font.render("Draw in the air with your palm → magical galaxy particles appear. Release to fill the shape!", True,(200,200,220))
    screen.blit(help_text,(8,HEIGHT-26))

    pygame.display.flip()
    clock.tick(60)
