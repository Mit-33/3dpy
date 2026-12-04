import math
import time

WIDTH = 64
HEIGHT = 24

screen: list[list[tuple[str, float]]] = [[(" ",1) for i in range(WIDTH)] for j in range(HEIGHT)]

transform:list[int] = [0,0,0]

def line_empty(line):
    return all(item[0] == " " for item in line)

def clear_line(n=1):
	LINE_UP = '\033[1A'
	LINE_CLEAR = '\x1b[2K'
	for i in range(n):
		print(LINE_UP, end=LINE_CLEAR)

def clear_screen():
    clear_line(HEIGHT+2)
    for line in screen:
        if not line_empty(line):
            line[:] = [(" ",1)]*WIDTH

def print_screen():
    for line in screen:
        if line_empty(line):
            print(" "*WIDTH+"|")
        else:
            print("".join(list(zip(*line))[0])+"|")
    print("-"*WIDTH+"+")

def clearmat():
    transform[:] = [0,0,0]

def translate(x:int,y:int,z:int):
    transform[0] += x
    transform[1] += y
    transform[2] += z

def test_cote(A:list[int],B:list[int],P:list[int]) -> int:
    return ((P[0]-A[0])*(B[1]-A[1])-(P[1]-A[1])*(B[0]-A[0]))

def barycentric_interpolation(p:list[int],p0:list[int],p1:list[int],p2:list[int],
                              v0:int,v1:int,v2:int) -> float|None:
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

def draw_triangle(pt0:list[int],
           pt1:list[int],
           pt2:list[int],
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

    minx = min(list(zip(pt0,pt1,pt2))[0])
    miny = min(list(zip(pt0,pt1,pt2))[1])

    maxx = max(list(zip(pt0,pt1,pt2))[0])
    maxy = max(list(zip(pt0,pt1,pt2))[1])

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

                if 0<=dx<WIDTH and 0<=dy<HEIGHT and (z<=screen[dy][dx][1] or screen[dy][dx][0] == " "):
                    screen[dy][dx] = (char,z)

def render():
    clear_screen()

    draw_triangle([-24,0,2],[0,20,2],[24,0,2],"x",True)
    draw_triangle([0,0,1],[0,20,2],[24,0,2],"|",True)
    draw_triangle([0,0,1],[-24,0,2],[24,0,2],"-",True)

    print_screen()

if __name__ == "__main__":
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