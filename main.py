import math
import sys
import os

from sympy import li

# sys.argv.append("--terminal")

WIDTH = 1024//4
HEIGHT = 768//4
if "--terminal" in sys.argv:
    WIDTH = os.get_terminal_size().columns-1
    HEIGHT = os.get_terminal_size().lines-4

screen: list[list[tuple[str, float]]] = [[("#FFFFFF",0) for i in range(WIDTH)] for j in range(HEIGHT)]

transform:list[float] = [0,0,0]

def line_empty(line):
    return all(item[0] == "#FFFFFF" for item in line)

def clear_line(n=1):
	LINE_UP = '\033[1A'
	LINE_CLEAR = '\x1b[2K'
	for i in range(n):
		print(LINE_UP, end=LINE_CLEAR)

def clear_screen():
    if ("--terminal" in sys.argv):
        clear_line(HEIGHT+2)
    for line in screen:
        if not line_empty(line):
            line[:] = [("#FFFFFF",0)]*WIDTH

colors:dict[str,str] = {
    "#FF0000": "\033[41m \033[0m",
    "#00FF00": "\033[42m \033[0m",
    "#0000FF": "\033[44m \033[0m",
    "#FFFFFF": " "
}

def print_screen():
    myscreen = screen.copy()
    if "--terminal" in sys.argv:
        for line in myscreen:
            for i,(color,z) in enumerate(line):
                line[i] = (colors[color],z)
            if line_empty(line):
                print(" "*WIDTH+"|")
            else:
                print("".join(list(zip(*line))[0])+"|")
        print("-"*WIDTH+"+")
    else:
        for y,line in enumerate(myscreen):
            if not line_empty(line):
                for x,(color,z) in enumerate(line):
                    surf = pygame.Surface((SIZE,SIZE))

                    surf.fill(color)

                    SCREEN.blit(surf,(x*SIZE,y*SIZE))

def clearmat():
    transform[:] = [0,0,0]

def translate(x:float,y:float,z:float):
    transform[0] += x
    transform[1] += y
    transform[2] += z

def test_cote(A:list[float],B:list[float],P:list[float]) -> float:
    return ((P[0]-A[0])*(B[1]-A[1])-(P[1]-A[1])*(B[0]-A[0]))

def barycentric_interpolation(p:list[float],p0:list[float],p1:list[float],p2:list[float],
                              v0:float,v1:float,v2:float) -> float|None:
    x,y = p

    x0,y0 = p0
    x1,y1 = p1
    x2,y2 = p2

    d = (y1-y2)*(x0-x2)+(x2-x1)*(y0-y2)

    if d == 0:
        return 

    w0 = ((y1-y2)*(x-x2)+(x2-x1)*(y-y2))/d
    w1 = ((y2-y0)*(x-x2)+(x0-x2)*(y-y2))/d

    w2 = 1-w0-w1
    return w0*v0+w1*v1+w2*v2

def draw_triangle(pt0:list[float],
           pt1:list[float],
           pt2:list[float],
           char:str,dbl:bool=False):
    pt0,pt1,pt2 = pt0.copy(),pt1.copy(),pt2.copy()
    for i,item in enumerate(transform):
        pt0[i] += item
        pt1[i] += item
        pt2[i] += item
        
    # buff00 = pt0[0] / ((pt0[2]-1)*-0.1-1)
    # buff01 = pt0[1] / ((pt0[2]-1)*-0.1-1)
    # buff10 = pt1[0] / ((pt1[2]-1)*-0.1-1)
    # buff11 = pt1[1] / ((pt1[2]-1)*-0.1-1)
    # buff20 = pt2[0] / ((pt2[2]-1)*-0.1-1)
    # buff21 = pt2[1] / ((pt2[2]-1)*-0.1-1)

    # pt0[0] = int(buff00)
    # pt0[1] = int(buff01)
    # pt1[0] = int(buff10)
    # pt1[1] = int(buff11)
    # pt2[0] = int(buff20)
    # pt2[1] = int(buff21)

    pt0[0] //= -pt0[2]
    pt0[1] //= -pt0[2]
    pt1[0] //= -pt1[2]
    pt1[1] //= -pt1[2]
    pt2[0] //= -pt2[2]
    pt2[1] //= -pt2[2]

    minx = int(min(list(zip(pt0,pt1,pt2))[0]))
    miny = int(min(list(zip(pt0,pt1,pt2))[1]))

    maxx = int(max(list(zip(pt0,pt1,pt2))[0]))
    maxy = int(max(list(zip(pt0,pt1,pt2))[1]))

    for y in range(miny,maxy+1):
        for x in range(minx,maxx+1):
            tst0 = test_cote(pt0,pt1,[x,y]) >= 0 and test_cote(pt1,pt2,[x,y]) >= 0 and test_cote(pt2,pt0,[x,y]) >= 0
            tst1 = test_cote(pt0,pt1,[x,y]) <= 0 and test_cote(pt1,pt2,[x,y]) <= 0 and test_cote(pt2,pt0,[x,y]) <= 0

            # print(x,y,tst0,tst1)

            if tst0 or (tst1 and dbl):

                z = barycentric_interpolation([x,y],pt0[:2],pt1[:2],pt2[:2],pt0[2],pt1[2],pt2[2])

                if z is None:
                    continue

                dx = int(x+WIDTH/2)
                dy = int(y+HEIGHT/2)

                if 0<=dx<WIDTH and 0<=dy<HEIGHT and (z<screen[dy][dx][1] or screen[dy][dx][1] == 0):
                    screen[dy][dx] = (char,z)

def render():
    clear_screen()
    draw_triangle([-WIDTH//2,0,2],[0,HEIGHT//2,2],[WIDTH//2,0,2],"#FF0000",True)
    draw_triangle([0,0,1],[-WIDTH//2,0,2],[WIDTH//2,0,2],"#00FF00",True)
    draw_triangle([0,0,1],[0,HEIGHT//2,2],[WIDTH//2,0,2],"#0000FF",True)

    # print(screen)
    print_screen()

if __name__ == "__main__":
    if "--terminal" in sys.argv:
        state = ""

        rep = ""
        while rep != "stop":
            rep = input()
            state = rep if rep else state
            if state == "z":
                translate(0,1,0)
            elif state == "s":
                translate(0,-1,0)
            elif state == "q":
                translate(1,0,0)
            elif state == "d":
                translate(-1,0,0)
            elif state == "r":
                translate(0,0,1)
            elif state == "f":
                translate(0,0,-1)
            render()
        # print(transform)
        # print(screen)
    else:
        import pygame
        pygame.init()

        SIZE = 4

        SCREEN = pygame.display.set_mode((WIDTH*SIZE,HEIGHT*SIZE))

        clock = pygame.time.Clock()

        last = 0

        direction = [0,0,0]

        while True:
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if e.type == pygame.KEYDOWN:
                    if e.key == pygame.K_z:
                        direction = [0,1,0]
                    elif e.key == pygame.K_s:
                        direction = [0,-1,0]
                    elif e.key == pygame.K_q:
                        direction = [1,0,0]
                    elif e.key == pygame.K_d:
                        direction = [-1,0,0]
                    elif e.key == pygame.K_r:
                        direction = [0,0,1]
                    elif e.key == pygame.K_f:
                        direction = [0,0,-1]
                elif e.type == pygame.KEYUP:
                    direction = [0,0,0]

            if pygame.time.get_ticks() - last > 50:
                translate(*direction)
                last = pygame.time.get_ticks()

            SCREEN.fill("white")
            render()

            pygame.display.flip()

            clock.tick(60)
