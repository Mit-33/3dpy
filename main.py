import math
import sys
import os

import pygame.surfarray

# sys.argv.append("--terminal")

SIZE = 1

WIDTH = 1024//SIZE
HEIGHT = 768//SIZE
if "--terminal" in sys.argv:
    WIDTH = os.get_terminal_size().columns-1
    HEIGHT = os.get_terminal_size().lines-4

screen: list[list[tuple[str, float]]] = [[("#FFFFFF",0) for i in range(WIDTH)] for j in range(HEIGHT)]

transform:list[float] = [0,0,0]
rgb_surface = None
rgb_pixels = None
rgb_cache = {
    "#FF0000": (255, 0, 0),
    "#00FF00": (0, 255, 0),
    "#0000FF": (0, 0, 255),
    "#FFFFFF": (255, 255, 255),
}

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
        line[:] = [("#FFFFFF",0)]*WIDTH

colors:dict[str,str] = {
    "#FF0000": "\033[41m \033[0m",
    "#00FF00": "\033[42m \033[0m",
    "#0000FF": "\033[44m \033[0m",
    "#FFFFFF": " "
}

def print_screen():
    global rgb_surface, rgb_pixels
    if "--terminal" in sys.argv:
        for line in screen:
            for i,(color,z) in enumerate(line):
                line[i] = (colors[color],z)
            if line_empty(line):
                print(" "*WIDTH+"|")
            else:
                print("".join(list(zip(*line))[0])+"|")
        print("-"*WIDTH+"+")
    else:
        if rgb_surface is None or rgb_surface.get_size() != (WIDTH, HEIGHT):
            rgb_surface = pygame.Surface((WIDTH, HEIGHT))
        if rgb_pixels is None:
            rgb_pixels = pygame.surfarray.pixels3d(rgb_surface)
        rgb_pixels[:] = rgb_cache["#FFFFFF"]

        for y,line in enumerate(screen):
            x = 0
            while x < WIDTH:
                color = line[x][0]
                if color == "#FFFFFF":
                    x += 1
                    continue

                end = x + 1
                while end < WIDTH and line[end][0] == color:
                    end += 1
                rgb_pixels[x:end,y] = rgb_cache[color]
                x = end

        if SIZE == 1:
            rgb_pixels = None
            SCREEN.blit(rgb_surface, (0, 0))
        else:
            rgb_pixels = None
            pygame.transform.scale(rgb_surface, (WIDTH*SIZE, HEIGHT*SIZE), SCREEN)

def clearmat():
    transform[:] = [0,0,0]

def translate(x:float,y:float,z:float):
    transform[0] += x
    transform[1] += y
    transform[2] += z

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

    if minx < -WIDTH//2:
        minx = -WIDTH//2
    if miny < -HEIGHT//2:
        miny = -HEIGHT//2
    if maxx >= WIDTH//2:
        maxx = WIDTH//2-1
    if maxy >= HEIGHT//2:
        maxy = HEIGHT//2-1

    ax0, ay0 = pt0[0], pt0[1]
    bx0, by0 = pt1[0], pt1[1]
    cx0, cy0 = pt2[0], pt2[1]

    edge0_a = by0 - ay0
    edge0_b = ax0 - bx0
    edge0_c = ay0 * bx0 - ax0 * by0

    edge1_a = cy0 - by0
    edge1_b = bx0 - cx0
    edge1_c = by0 * cx0 - bx0 * cy0

    edge2_a = ay0 - cy0
    edge2_b = cx0 - ax0
    edge2_c = cy0 * ax0 - cx0 * ay0

    denominator = (pt1[1]-pt2[1])*(pt0[0]-pt2[0])+(pt2[0]-pt1[0])*(pt0[1]-pt2[1])
    if denominator == 0:
        return

    w0_a = pt1[1]-pt2[1]
    w0_b = pt2[0]-pt1[0]
    w0_c = -(w0_a*pt2[0]+w0_b*pt2[1])

    w1_a = pt2[1]-pt0[1]
    w1_b = pt0[0]-pt2[0]
    w1_c = -(w1_a*pt2[0]+w1_b*pt2[1])

    z0, z1, z2 = pt0[2], pt1[2], pt2[2]
    dz0 = z0-z2
    dz1 = z1-z2
    z_a = (dz0*w0_a+dz1*w1_a)/denominator
    z_b = (dz0*w0_b+dz1*w1_b)/denominator
    z_c = z2+(dz0*w0_c+dz1*w1_c)/denominator

    for y in range(miny,maxy+1):
        edge0 = edge0_a*minx+edge0_b*y+edge0_c
        edge1 = edge1_a*minx+edge1_b*y+edge1_c
        edge2 = edge2_a*minx+edge2_b*y+edge2_c
        z = z_a*minx+z_b*y+z_c

        for x in range(minx,maxx+1):
            inside_positive = edge0 >= 0 and edge1 >= 0 and edge2 >= 0
            inside_negative = dbl and edge0 <= 0 and edge1 <= 0 and edge2 <= 0

            if inside_positive or inside_negative:
                dx = int(x+WIDTH/2)
                dy = int(y+HEIGHT/2)

                if 0<=dx<WIDTH and 0<=dy<HEIGHT and (z<=screen[dy][dx][1] or screen[dy][dx][1] == 0):
                    screen[dy][dx] = (char,z)

            edge0 += edge0_a
            edge1 += edge1_a
            edge2 += edge2_a
            z += z_a

def render():
    clear_screen()
    draw_triangle([-WIDTH//2,0,2],[0,HEIGHT//2,2],[WIDTH//2,0,2],"#FF0000",True)
    draw_triangle([0,0,1],[-WIDTH//2,0,2],[WIDTH//2,0,2],"#00FF00",True)
    draw_triangle([0,0,1],[0,HEIGHT//2,2],[WIDTH//2,0,2],"#0000FF",True)

    # draw_triangle([WIDTH//6,HEIGHT//6,1],[-WIDTH//6,HEIGHT//6,2],[-WIDTH//6,-HEIGHT//6,2],"#FF0000",True)
    # draw_triangle([-WIDTH//6,-HEIGHT//6,2],[WIDTH//6,-HEIGHT//6,1],[WIDTH//6,HEIGHT//6,1],"#FF0000",True)

    # draw_triangle([WIDTH//6,HEIGHT//6,2],[-WIDTH//6,HEIGHT//6,1],[-WIDTH//6,-HEIGHT//6,1],"#0000FF",True)
    # draw_triangle([-WIDTH//6,-HEIGHT//6,1],[WIDTH//6,-HEIGHT//6,2],[WIDTH//6,HEIGHT//6,2],"#0000FF",True)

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
                translate(0,HEIGHT/256,0)
            elif state == "s":
                translate(0,-HEIGHT/256,0)
            elif state == "q":
                translate(HEIGHT/256,0,0)
            elif state == "d":
                translate(-HEIGHT/256,0,0)
            elif state == "r":
                translate(0,0,HEIGHT/256/10)
            elif state == "f":
                translate(0,0,-HEIGHT/256/10)
            render()
        # print(transform)
        # print(screen)
    else:
        import pygame
        pygame.init()

        SCREEN = pygame.display.set_mode((WIDTH*SIZE,HEIGHT*SIZE))

        clock = pygame.time.Clock()

        lastTrans = 0
        lastTick = 0
        tick = 1

        direction = [0,0,0]

        font = pygame.font.SysFont("Arial",24)
        surf = pygame.Surface((0,0))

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

            if pygame.time.get_ticks() - lastTrans > 25:
                translate(*direction)
                lastTrans = pygame.time.get_ticks()
            

            SCREEN.fill("white")
            render()

            if pygame.time.get_ticks() - lastTick > 250:
                # print(1/(tick/1000))
                lastTick = pygame.time.get_ticks()
                surf = font.render(str(int(1/(tick/1000))),True,"#000000")

            SCREEN.blit(surf,(10,10))

            pygame.display.flip()

            tick=clock.tick(60)
